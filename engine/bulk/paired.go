package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"slices"
	"sync"

	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	gp "google.golang.org/protobuf/proto"
)

type baselineValues struct {
	Key    string
	Values []float64
}

func pairedRequest(base *proto.RaidSimRequest, gear *proto.EquipmentSpec) *proto.RaidSimRequest {
	request := gp.Clone(base).(*proto.RaidSimRequest)
	request.SimOptions.Precision = nil
	request.SimOptions.Iterations = max(12500, request.SimOptions.Iterations)
	request.SimOptions.SaveAllValues = true
	request.SimOptions.Debug = false
	request.SimOptions.DebugFirstIteration = false
	if request.SimOptions.RandomSeed == 0 {
		request.SimOptions.RandomSeed = 17012026
	}
	player := request.Raid.Parties[0].Players[0]
	player.Equipment = gp.Clone(gear).(*proto.EquipmentSpec)
	if consumes := player.GetConsumables(); consumes != nil {
		for _, hand := range []struct {
			slot proto.ItemSlot
			id   *int32
		}{{proto.ItemSlot_ItemSlotMainHand, &consumes.MhImbueId}, {proto.ItemSlot_ItemSlotOffHand, &consumes.OhImbueId}} {
			if *hand.id != core.DenseSharpeningStoneID && *hand.id != core.DenseWeightstoneID {
				continue
			}
			*hand.id = 0
			if int(hand.slot) >= len(gear.Items) || gear.Items[hand.slot] == nil {
				continue
			}
			item := core.GetItemByID(gear.Items[hand.slot].Id)
			if item == nil {
				continue
			}
			if slices.Contains(core.SharpWeaponTypes, item.WeaponType) {
				*hand.id = core.DenseSharpeningStoneID
			}
			if slices.Contains(core.BluntWeaponTypes, item.WeaponType) {
				*hand.id = core.DenseWeightstoneID
			}
		}
	}
	return request
}

func distribution(values []float64, seed int64) *proto.DistributionMetrics {
	metrics := &proto.DistributionMetrics{Min: math.Inf(1)}
	var sum, squares float64
	for i, value := range values {
		sum += value
		squares += value * value
		if value > metrics.Max {
			metrics.Max = value
			metrics.MaxSeed = seed + int64(i)
		}
		if value <= metrics.Min {
			metrics.Min = value
			metrics.MinSeed = seed + int64(i)
		}
	}
	n := float64(len(values))
	metrics.Avg = sum / n
	metrics.Stdev = math.Sqrt(math.Max(0, squares/n-metrics.Avg*metrics.Avg))
	metrics.AggregatorData = &proto.AggregatorData{N: int32(len(values)), SumSq: squares}
	return metrics
}

func pairedError(values, baseline []float64) float64 {
	var mean, m2 float64
	for i, value := range values {
		delta := value - baseline[i]
		change := delta - mean
		mean += change / float64(i+1)
		m2 += change * (delta - mean)
	}
	return math.Sqrt(math.Max(0, m2) / float64(len(values)) / float64(len(values)))
}

func simulateValues(request *proto.RaidSimRequest) ([]float64, error) {
	result := core.RunRaidSim(request)
	if result.Error != nil && result.Error.Message != "" {
		return nil, fmt.Errorf("paired sim: %s", result.Error.Message)
	}
	values := result.GetRaidMetrics().GetDps().GetAllValues()
	if len(values) != int(request.SimOptions.Iterations) {
		return nil, fmt.Errorf("incomplete paired values: %d", len(values))
	}
	for _, value := range values {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return nil, fmt.Errorf("invalid paired value")
		}
	}
	return values, nil
}

func pairedSim(request *proto.BulkSimRequest, workers int, cachePath string) (*proto.BulkSimResult, error) {
	if request.BaseRequest == nil || request.BaseRequest.Raid == nil || len(request.BaseRequest.Raid.Parties) != 1 || len(request.BaseRequest.Raid.Parties[0].Players) != 1 || request.BaseRequest.SimOptions == nil {
		return nil, fmt.Errorf("paired comparisons require one player and simulation settings")
	}
	base := request.BaseRequest
	gear := base.Raid.Parties[0].Players[0].Equipment
	if gear == nil {
		return nil, fmt.Errorf("paired baseline gear missing")
	}
	if db := base.Raid.Parties[0].Players[0].Database; db != nil {
		core.AddToDatabase(db)
	}
	baselineRequest := pairedRequest(base, gear)
	bytes, err := gp.MarshalOptions{Deterministic: true}.Marshal(baselineRequest)
	if err != nil {
		return nil, err
	}
	key := fmt.Sprintf("%x", sha256.Sum256(bytes))
	baseline := baselineValues{}
	if cachePath != "" {
		if data, err := os.ReadFile(cachePath); err == nil {
			_ = json.Unmarshal(data, &baseline)
		}
	}
	valid := baseline.Key == key && len(baseline.Values) == int(baselineRequest.SimOptions.Iterations)
	for _, v := range baseline.Values {
		if math.IsNaN(v) || math.IsInf(v, 0) {
			valid = false
		}
	}
	if !valid {
		values, err := simulateValues(baselineRequest)
		if err != nil {
			return nil, err
		}
		baseline = baselineValues{key, values}
		if cachePath != "" {
			data, _ := json.Marshal(baseline)
			if err := os.WriteFile(cachePath+".pending", data, 0600); err != nil {
				return nil, err
			}
			if err := os.Rename(cachePath+".pending", cachePath); err != nil {
				return nil, err
			}
		}
	}
	result := &proto.BulkSimResult{Baseline: &proto.BulkGearResult{CandidateIndex: -1, Gear: gear, DpsMetrics: distribution(baseline.Values, baselineRequest.SimOptions.RandomSeed)}, TopResults: make([]*proto.BulkGearResult, len(request.Candidates))}
	jobs := make(chan int)
	var wg sync.WaitGroup
	var mutex sync.Mutex
	var failure error
	done := 0
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for index := range jobs {
				candidate := request.Candidates[index]
				if candidate == nil || candidate.Gear == nil {
					mutex.Lock()
					failure = fmt.Errorf("missing candidate gear")
					mutex.Unlock()
					continue
				}
				sim := pairedRequest(base, candidate.Gear)
				values, err := simulateValues(sim)
				mutex.Lock()
				if err != nil {
					failure = err
				} else {
					result.TopResults[index] = &proto.BulkGearResult{CandidateIndex: candidate.Index, Gear: candidate.Gear, DpsMetrics: distribution(values, sim.SimOptions.RandomSeed), PairedErrorToBaseline: pairedError(values, baseline.Values)}
				}
				done++
				fmt.Fprintf(os.Stderr, "Bulk progress: %d / %d; stage DirectPairs\n", done*len(baseline.Values), len(request.Candidates)*len(baseline.Values))
				mutex.Unlock()
			}
		}()
	}
	for index := range request.Candidates {
		jobs <- index
	}
	close(jobs)
	wg.Wait()
	if failure != nil {
		return nil, failure
	}
	return result, nil
}
