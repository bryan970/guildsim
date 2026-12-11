package conditions

import (
	"encoding/json"
	"fmt"
	"github.com/wowsims/forever/sim/core/proto"
	"google.golang.org/protobuf/encoding/protojson"
	gp "google.golang.org/protobuf/proto"
)

// Public presets choose a zone. Personal fights use only their explicit conditions.
func Apply(enc *proto.Encounter, overrides, profile json.RawMessage) error {
	enc.AreaTypes = nil
	enc.ZoneId = 0
	enc.TimeOfDay = 0
	enc.Season = 0
	enc.InWater = false
	if err := applyEncounter(enc, overrides); err != nil {
		return err
	}
	if len(profile) == 0 || string(profile) == "null" {
		return nil
	}
	var p struct {
		Target    json.RawMessage `json:"target"`
		Encounter json.RawMessage `json:"encounter"`
	}
	if err := json.Unmarshal(profile, &p); err != nil {
		return err
	}
	if err := applyEncounter(enc, p.Encounter); err != nil {
		return err
	}
	if len(p.Target) == 0 || string(p.Target) == "null" {
		return nil
	}
	var fields map[string]json.RawMessage
	if err := json.Unmarshal(p.Target, &fields); err != nil {
		return err
	}
	for k := range fields {
		if k != "mobType" && k != "creatureFamily" {
			return fmt.Errorf("unsupported fight target override: %s", k)
		}
	}
	target := &proto.Target{}
	if err := protojson.Unmarshal(p.Target, target); err != nil {
		return err
	}
	if _, ok := proto.MobType_name[int32(target.MobType)]; !ok {
		return fmt.Errorf("invalid mob type")
	}
	if _, ok := proto.CreatureFamily_name[int32(target.CreatureFamily)]; !ok {
		return fmt.Errorf("invalid creature family")
	}
	for _, t := range enc.Targets {
		if _, ok := fields["mobType"]; ok {
			t.MobType = target.MobType
		}
		if _, ok := fields["creatureFamily"]; ok {
			t.CreatureFamily = target.CreatureFamily
		}
	}
	return nil
}

func applyEncounter(enc *proto.Encounter, raw json.RawMessage) error {
	if len(raw) == 0 || string(raw) == "null" {
		return nil
	}
	var fields map[string]json.RawMessage
	if err := json.Unmarshal(raw, &fields); err != nil {
		return err
	}
	for k := range fields {
		switch k {
		case "areaTypes", "zoneId", "timeOfDay", "season", "inWater":
		default:
			return fmt.Errorf("unsupported encounter condition: %s", k)
		}
	}
	// Merging decoded messages would discard an explicit false or zero override.
	data, err := protojson.Marshal(enc)
	if err != nil {
		return err
	}
	var merged map[string]json.RawMessage
	if err = json.Unmarshal(data, &merged); err != nil {
		return err
	}
	for k, v := range fields {
		merged[k] = v
	}
	data, err = json.Marshal(merged)
	if err != nil {
		return err
	}
	next := &proto.Encounter{}
	if err = protojson.Unmarshal(data, next); err != nil {
		return err
	}
	if next.ZoneId < 0 {
		return fmt.Errorf("invalid encounter zone")
	}
	if next.TimeOfDay != 0 && next.TimeOfDay != proto.AreaType_AreaTypeDay && next.TimeOfDay != proto.AreaType_AreaTypeNight {
		return fmt.Errorf("invalid encounter time")
	}
	if next.Season != 0 && (next.Season < proto.AreaType_AreaTypeSpring || next.Season > proto.AreaType_AreaTypeWinter) {
		return fmt.Errorf("invalid encounter season")
	}
	for _, a := range next.AreaTypes {
		if _, ok := proto.AreaType_name[int32(a)]; !ok {
			return fmt.Errorf("invalid encounter area")
		}
	}
	gp.Reset(enc)
	gp.Merge(enc, next)
	return nil
}
