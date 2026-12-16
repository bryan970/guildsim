// Merge the same verified records into both public database formats.
package main

import (
	"flag"
	"github.com/wowsims/forever/sim/core/proto"
	"google.golang.org/protobuf/encoding/protojson"
	gp "google.golang.org/protobuf/proto"
	"guildsim/beta/overlays"
	"os"
	"path/filepath"
)

func main() {
	root := flag.String("root", "", "public database directory")
	flag.Parse()
	path := filepath.Join(*root, "db.json")
	b, err := os.ReadFile(path)
	must(err)
	db := &proto.UIDatabase{}
	must(protojson.Unmarshal(b, db))
	seen := map[int32]bool{}
	added := false
	for _, i := range db.Items {
		seen[i.Id] = true
	}
	for _, i := range overlays.Database().Items {
		if !seen[i.Id] {
			db.Items = append(db.Items, i)
			seen[i.Id] = true
			added = true
		}
	}
	if added {
		b, err = (protojson.MarshalOptions{UseEnumNumbers: true}).Marshal(db)
		must(err)
		must(os.WriteFile(path, b, 0644))
	}
	binPath := filepath.Join(*root, "db.bin")
	if existing, readErr := os.ReadFile(binPath); readErr == nil {
		prior := &proto.UIDatabase{}
		if gp.Unmarshal(existing, prior) == nil && gp.Equal(prior, db) {
			return
		}
	}
	b, err = (gp.MarshalOptions{Deterministic: true}).Marshal(db)
	must(err)
	must(os.WriteFile(binPath, b, 0644))
}
func must(err error) {
	if err != nil {
		panic(err)
	}
}
