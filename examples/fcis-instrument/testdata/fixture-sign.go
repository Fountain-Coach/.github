// Fixture only. Generates an ephemeral key; never consumes an owner key.
package main

import (
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
)

func must(e error) {
	if e != nil {
		panic(e)
	}
}
func main() {
	if len(os.Args) != 2 {
		panic("fixture package path required")
	}
	root := os.Args[1]
	raw, e := os.ReadFile(filepath.Join(root, "manifest.json"))
	must(e)
	var m struct {
		Files map[string]string `json:"files"`
	}
	must(json.Unmarshal(raw, &m))
	for path, want := range m.Files {
		b, e := os.ReadFile(filepath.Join(root, path))
		must(e)
		h := sha256.Sum256(b)
		if hex.EncodeToString(h[:]) != want {
			panic("fixture payload digest mismatch")
		}
	}
	pub, key, e := ed25519.GenerateKey(rand.Reader)
	must(e)
	message := append([]byte("fcis-instrument-package-v1\n"), raw...)
	sig := ed25519.Sign(key, message)
	if !ed25519.Verify(pub, message, sig) || ed25519.Verify(pub, append(append([]byte{}, message...), '\n'), sig) {
		panic("fixture signature/tamper check failed")
	}
	h := sha256.Sum256(pub)
	proof := map[string]string{"keyID": "ed25519:" + base64.RawURLEncoding.EncodeToString(h[:]), "signature": base64.RawURLEncoding.EncodeToString(sig)}
	b, e := json.Marshal(proof)
	must(e)
	must(os.Mkdir(filepath.Join(root, "proof"), 0700))
	must(os.WriteFile(filepath.Join(root, "proof/admission.sig"), b, 0600))
	fmt.Println("FIXTURE SIGNATURE PASS; ephemeral test identity only, no owner authority")
}
