package conditions

import (
	"encoding/json"
	"github.com/wowsims/forever/sim/core/proto"
	"testing"
)

func TestPersonalConditionsDoNotInheritPresetZone(t *testing.T) {
	e := &proto.Encounter{ZoneId: 16597, TimeOfDay: 12, Season: 15, InWater: true, AreaTypes: []proto.AreaType{1}, Duration: 180, Targets: []*proto.Target{{Level: 63}}}
	if err := Apply(e, nil, nil); err != nil {
		t.Fatal(err)
	}
	if e.ZoneId != 0 || e.TimeOfDay != 0 || e.Season != 0 || e.InWater || len(e.AreaTypes) != 0 || e.Duration != 180 || e.Targets[0].Level != 63 {
		t.Fatalf("unexpected encounter: %v", e)
	}
}
func TestProfileConditionsOverrideAndPreserveTargetStats(t *testing.T) {
	e := &proto.Encounter{Targets: []*proto.Target{{Level: 63}}}
	err := Apply(e, json.RawMessage(`{"zoneId":616,"timeOfDay":11,"inWater":true}`), json.RawMessage(`{"target":{"mobType":6},"encounter":{"zoneId":17185,"timeOfDay":12,"season":16,"inWater":false}}`))
	if err != nil {
		t.Fatal(err)
	}
	if e.ZoneId != 17185 || e.TimeOfDay != 12 || e.Season != 16 || e.InWater || e.Targets[0].MobType != 6 || e.Targets[0].Level != 63 {
		t.Fatalf("conditions lost: %v", e)
	}
}
func TestInvalidConditionsFail(t *testing.T) {
	for _, raw := range []string{`{"zoneId":-1}`, `{"timeOfDay":14}`, `{"season":11}`, `{"inWater":1}`, `{"areaTypes":[99]}`, `{"duration":300}`} {
		if Apply(&proto.Encounter{}, json.RawMessage(raw), nil) == nil {
			t.Errorf("accepted %s", raw)
		}
	}
}
