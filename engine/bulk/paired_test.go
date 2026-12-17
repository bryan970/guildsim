package main

import (
 "math"
 "testing"

 "github.com/wowsims/forever/sim/core"
 "github.com/wowsims/forever/sim/core/proto"
 gp "google.golang.org/protobuf/proto"
)

func TestPairedDifferenceAndDistribution(t *testing.T) {
 baseline:=[]float64{10,20,30,40}
 shifted:=[]float64{15,25,35,45}
 if pairedError(shifted,baseline)!=0 {t.Fatal("a constant gain has no paired variance")}
 if math.Abs(pairedError([]float64{11,19,31,39},baseline)-0.5)>1e-12 {t.Fatal("paired standard error differs")}
 metrics:=distribution(baseline,100)
 if metrics.Avg!=25 || math.Abs(metrics.Stdev-math.Sqrt(125))>1e-12 || metrics.AggregatorData.N!=4 || metrics.MinSeed!=100 || metrics.MaxSeed!=103 {t.Fatal(metrics)}
}

func TestPairedRequestPreservesInputAndFitsDenseStone(t *testing.T) {
 base:=&proto.RaidSimRequest{Raid:&proto.Raid{Parties:[]*proto.Party{{Players:[]*proto.Player{{Equipment:&proto.EquipmentSpec{},Consumables:&proto.ConsumesSpec{MhImbueId:core.DenseSharpeningStoneID}}}}}},SimOptions:&proto.SimOptions{Iterations:5000}}
 old:=gp.Clone(base)
 // Destiny is a sharp two-hander; Ironforge Greathammer is blunt.
 for _,test:=range []struct{id int32;want int32}{{647,core.DenseSharpeningStoneID},{279895,core.DenseWeightstoneID}} {
  gear:=&proto.EquipmentSpec{Items:make([]*proto.ItemSpec,17)};gear.Items[14]=&proto.ItemSpec{Id:test.id}
  request:=pairedRequest(base,gear)
  if request.SimOptions.Iterations!=12500 || !request.SimOptions.SaveAllValues || request.SimOptions.RandomSeed==0 {t.Fatal("paired precision or seed missing")}
  if request.Raid.Parties[0].Players[0].Consumables.MhImbueId!=test.want {t.Fatal("weapon imbue differs")}
 }
 if !gp.Equal(base,old) {t.Fatal("input request changed")}
}
