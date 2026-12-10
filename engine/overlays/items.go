// Package overlays supplies verified item records absent from the pinned upstream database.
package overlays

import (
	"embed"
	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	"google.golang.org/protobuf/encoding/protojson"
)

//go:embed justice.json
var files embed.FS

func Database() *proto.UIDatabase {
	b, err := files.ReadFile("justice.json")
	if err != nil {
		panic(err)
	}
	db := &proto.UIDatabase{}
	if err = protojson.Unmarshal(b, db); err != nil {
		panic(err)
	}
	return db
}

func init() {
	db := &proto.SimDatabase{}
	for _, i := range Database().Items {
		db.Items = append(db.Items, &proto.SimItem{Id: i.Id, Name: i.Name, Type: i.Type, ArmorType: i.ArmorType,
			ClassAllowlist: i.ClassAllowlist, SetName: i.SetName, SetId: i.SetId, ScalingOptions: i.ScalingOptions})
	}
	core.AddToDatabase(db)
}
