package tanksim

import (
	"fmt"
	"math"

	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	"github.com/wowsims/forever/sim/core/stats"
)

type Scenario struct {
	TargetLevel int32    `json:"targetLevel"`
	IncomingHPS *float64 `json:"incomingHps,omitempty"`
	SwingSpeed  float64  `json:"swingSpeed"`
	BossDamage  float64  `json:"bossDamage"`
}

func (s Scenario) Normalized() (Scenario, error) {
	if s.TargetLevel == 0 {
		s.TargetLevel = 63
	}
	if s.SwingSpeed == 0 {
		s.SwingSpeed = 2
	}
	if s.BossDamage == 0 {
		s.BossDamage = 2601
	}
	if s.IncomingHPS == nil {
		v := 760.0
		s.IncomingHPS = &v
	}
	if s.TargetLevel < 60 || s.TargetLevel > 63 || s.SwingSpeed < .5 || s.SwingSpeed > 5 || s.BossDamage < 100 || s.BossDamage > 50000 || *s.IncomingHPS < 0 || *s.IncomingHPS > 10000 || math.IsNaN(*s.IncomingHPS) || math.IsInf(*s.IncomingHPS, 0) {
		return s, fmt.Errorf("invalid tank encounter settings")
	}
	return s, nil
}

// The gate uses permanent native stats, not temporary Shield Block coverage.
func Gate(p *proto.PlayerStats, targetLevel int32) map[string]any {
	defense := 300 + math.Floor(p.FinalStats.Stats[stats.DefenseRating]/core.DefenseRatingPerDefenseLevel+1e-8)
	required := 300 + (5+.2*float64(targetLevel-60))/.04
	crit := math.Max(0, 5+.2*float64(targetLevel-60)-p.FinalStats.PseudoStats[proto.PseudoStat_PseudoStatReducedCritTakenPercent])
	return map[string]any{"defense": defense, "requiredDefense": required, "defenseDeficit": math.Max(0, required-defense), "critChance": crit, "capEligible": defense+1e-6 >= required && crit <= 1e-6, "tankModel": "native-prot-warrior-1"}
}

func Metrics(m *proto.UnitMetrics, iterations int32) map[string]any {
	return map[string]any{"tps": m.Threat.Avg, "stdev": m.Threat.Stdev, "meanError95": 1.96 * m.Threat.Stdev / math.Sqrt(float64(iterations)), "dps": m.Dps.Avg, "dtps": m.Dtps.Avg, "tmi": m.GetTmi().GetAvg(), "survival": 1 - m.ChanceOfDeath, "iterations": iterations}
}
