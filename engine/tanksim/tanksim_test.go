package tanksim

import (
	"github.com/wowsims/forever/sim/common"
	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	"github.com/wowsims/forever/sim/core/stats"
	"github.com/wowsims/forever/sim/warrior/protection"
	"math"
	"testing"
)

func init() { protection.RegisterProtectionWarrior(); common.RegisterAllEffects() }

func fixture() *proto.RaidSimRequest {
	p := &proto.Player{Name: "Public tank fixture", Class: proto.Class_ClassWarrior, Race: proto.Race_RaceHuman, TalentsString: "05-05050005-150531120300001351", Equipment: core.GetGearSet("../upstream/ui/specs/warrior/protection/gear_sets", "prebis_balanced").GearSet, Rotation: core.GetAplRotation("../upstream/ui/specs/warrior/protection/apls", "default").Rotation, InFrontOfTarget: true, HealingModel: &proto.HealingModel{Hps: 760, CadenceSeconds: .3}}
	p.Spec = &proto.Player_ProtectionWarrior{ProtectionWarrior: &proto.ProtectionWarrior{Options: &proto.ProtectionWarrior_Options{ClassOptions: &proto.WarriorOptions{DefaultStance: proto.WarriorStance_WarriorStanceDefensive, UseBattleShout: true, QueueDelay: 250}}}}
	raid := core.SinglePlayerRaidProto(p, &proto.PartyBuffs{}, &proto.RaidBuffs{}, &proto.Debuffs{})
	raid.Tanks = []*proto.UnitReference{{Type: proto.UnitReference_Player, Index: 0}}
	encounter := core.MakeSingleTargetEncounter(0)
	encounter.Duration = 30
	encounter.Targets[0].Level = 63
	encounter.Targets[0].MinBaseDamage = 2601
	encounter.Targets[0].SwingSpeed = 2
	return &proto.RaidSimRequest{Raid: raid, Encounter: encounter, SimOptions: &proto.SimOptions{Iterations: 100, RandomSeed: 42}}
}

func computed(t *testing.T, r *proto.RaidSimRequest) *proto.PlayerStats {
	t.Helper()
	result := core.ComputeStats(&proto.ComputeStatsRequest{Raid: r.Raid, Encounter: r.Encounter})
	if result.ErrorResult != "" {
		t.Fatal(result.ErrorResult)
	}
	return result.RaidStats.Parties[0].Players[0]
}

func TestPermanentDefenseGateAtBoundary(t *testing.T) {
	r := fixture()
	p := r.Raid.Parties[0].Players[0]
	base := computed(t, r).FinalStats.Stats[stats.DefenseRating]
	for _, def := range []float64{439, 440, 441} {
		bonus := make([]float64, stats.ProtoStatsLen)
		bonus[stats.DefenseRating] = (def-300)*core.DefenseRatingPerDefenseLevel - base
		p.BonusStats = &proto.UnitStats{Stats: bonus}
		result := Gate(computed(t, r), 63)
		if result["defense"] != def || result["capEligible"] != (def >= 440) {
			t.Fatalf("defense %v: %v", def, result)
		}
	}
}

func TestTemporaryCoverageCannotReplacePermanentDefense(t *testing.T) {
	r := fixture()
	p := computed(t, r)
	p.FinalStats.PseudoStats[proto.PseudoStat_PseudoStatBlockPercent] = 100
	if Gate(p, 63)["capEligible"].(bool) {
		t.Fatal("block coverage bypassed permanent defense requirement")
	}
}

func TestCappedWarriorMakesThreatWhileTakingDamage(t *testing.T) {
	r := fixture()
	p := r.Raid.Parties[0].Players[0]
	base := computed(t, r).FinalStats.Stats[stats.DefenseRating]
	bonus := make([]float64, stats.ProtoStatsLen)
	bonus[stats.DefenseRating] = 140*core.DefenseRatingPerDefenseLevel - base
	p.BonusStats = &proto.UnitStats{Stats: bonus}
	if !Gate(computed(t, r), 63)["capEligible"].(bool) {
		t.Fatal("fixture is below cap")
	}
	result := core.RunRaidSim(r)
	if result.Error != nil {
		t.Fatal(result.Error)
	}
	m := Metrics(result.RaidMetrics.Parties[0].Players[0], 100)
	if m["tps"].(float64) <= 0 || m["dtps"].(float64) <= 0 || math.IsNaN(m["tps"].(float64)) {
		t.Fatalf("invalid native metrics: %v", m)
	}
}

func TestScenarioRetainsExplicitZeroHealing(t *testing.T) {
	zero := 0.0
	s, e := (Scenario{IncomingHPS: &zero}).Normalized()
	if e != nil || *s.IncomingHPS != 0 {
		t.Fatal("zero-healing scenario changed")
	}
	if _, e = (Scenario{TargetLevel: 64}).Normalized(); e == nil {
		t.Fatal("unsupported boss level accepted")
	}
}
