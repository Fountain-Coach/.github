// Synthetic FCIS software-peer reference. No production authorization or Store access.
package main

import (
	"bytes"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"regexp"
	"strconv"
	"time"
	"unicode/utf8"
)

var instrumentID = "example.hello"
var version = "0.1.0"
var role = "sender"

func operationID() string {
	if role == "receiver" {
		return instrumentID + ".receive"
	}
	return instrumentID + ".say"
}

const (
	operationVersion = "0.1.0"
	profileResource  = "midi-ci/property-exchange/instrument-profile"
	invokeTopic      = "reframe/capability.invoke"
	eventTopic       = "reframe/capability.event"
	wireVersion      = "reframe-midi2/1"
	maxPayload       = 32768
	maxRecord        = 37456
	safeInteger      = 9007199254740991
)

var token = regexp.MustCompile("^[A-Za-z0-9._:-]{1,128}$")
var errWire = errors.New("invalid or unsupported FCIS reference record")

func exactJSON(raw []byte, target any) error {
	if !utf8.Valid(raw) {
		return errWire
	}
	scan := json.NewDecoder(bytes.NewReader(raw))
	scan.UseNumber()
	var value func(int) error
	value = func(depth int) error {
		if depth > 32 {
			return errWire
		}
		t, e := scan.Token()
		if e != nil {
			return e
		}
		switch t {
		case json.Delim('{'):
			seen := map[string]bool{}
			for scan.More() {
				k, e := scan.Token()
				if e != nil {
					return e
				}
				key, ok := k.(string)
				if !ok || seen[key] {
					return errWire
				}
				seen[key] = true
				if e = value(depth + 1); e != nil {
					return e
				}
			}
			t, e = scan.Token()
			if e != nil || t != json.Delim('}') {
				return errWire
			}
		case json.Delim('['):
			for scan.More() {
				if e = value(depth + 1); e != nil {
					return e
				}
			}
			t, e = scan.Token()
			if e != nil || t != json.Delim(']') {
				return errWire
			}
		}
		return nil
	}
	if e := value(0); e != nil {
		return e
	}
	if _, e := scan.Token(); e != io.EOF {
		return errWire
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if e := d.Decode(target); e != nil {
		return e
	}
	if e := d.Decode(new(any)); e != io.EOF {
		return errWire
	}
	return nil
}

func decodeUMP(b []byte) ([]byte, error) {
	if len(b) < 16 || len(b) > maxRecord || len(b)%16 != 0 {
		return nil, errWire
	}
	var out []byte
	for i := 0; i < len(b); i += 16 {
		p := b[i : i+16]
		status := byte(2)
		if i == 0 {
			status = 1
		}
		if i+16 == len(b) {
			status = 3
			if i == 0 {
				status = 0
			}
		}
		n := int(p[1] & 15)
		if p[0] != 0x50 || p[1]>>4 != status || n < 1 || n > 14 || (i+16 < len(b) && n != 14) {
			return nil, errWire
		}
		for _, v := range p[2+n:] {
			if v != 0 {
				return nil, errWire
			}
		}
		out = append(out, p[2:2+n]...)
	}
	if len(out) < 2 || len(out) > maxPayload {
		return nil, errWire
	}
	return out, nil
}

func encodeUMP(raw []byte) ([]byte, error) {
	if len(raw) < 2 || len(raw) > maxPayload {
		return nil, errWire
	}
	var out []byte
	for off := 0; off < len(raw); {
		n := min(14, len(raw)-off)
		status := byte(2)
		if off == 0 {
			status = 1
		}
		if off+n == len(raw) {
			status = 3
			if off == 0 {
				status = 0
			}
		}
		p := make([]byte, 16)
		p[0] = 0x50
		p[1] = status<<4 | byte(n)
		copy(p[2:], raw[off:off+n])
		out = append(out, p...)
		off += n
	}
	return out, nil
}

func readRecord(r io.Reader) ([]byte, error) {
	var h [4]byte
	if _, e := io.ReadFull(r, h[:]); e != nil {
		return nil, e
	}
	n := binary.BigEndian.Uint32(h[:])
	if n < 16 || n > maxRecord || n%16 != 0 {
		return nil, errWire
	}
	b := make([]byte, n)
	if _, e := io.ReadFull(r, b); e != nil {
		return nil, e
	}
	return decodeUMP(b)
}
func writeRecord(w io.Writer, raw []byte) error {
	b, e := encodeUMP(raw)
	if e != nil {
		return e
	}
	var h [4]byte
	binary.BigEndian.PutUint32(h[:], uint32(len(b)))
	if _, e = w.Write(h[:]); e != nil {
		return e
	}
	n, e := w.Write(b)
	if e == nil && n != len(b) {
		return io.ErrShortWrite
	}
	return e
}

type wire struct {
	Topic          string            `json:"topic"`
	SchemaVersion  string            `json:"schemaVersion"`
	Correlation    string            `json:"correlationId"`
	Timestamp      uint64            `json:"timestamp"`
	QoS            string            `json:"qos"`
	Session        string            `json:"sessionId"`
	CapabilityMask uint64            `json:"capabilityMask"`
	TTL            *uint32           `json:"ttlMs,omitempty"`
	Payload        map[string]string `json:"payload"`
	Arguments      map[string]string `json:"arguments,omitempty"`
}
type flex struct {
	V      int    `json:"v"`
	TS     uint64 `json:"ts"`
	Corr   string `json:"corr"`
	Intent string `json:"intent"`
	Body   wire   `json:"body"`
}

func validWire(f flex) bool {
	e := f.Body
	if f.V != 1 || f.TS != e.Timestamp/1000000 || f.Corr != e.Correlation || f.Intent != e.Topic || e.Topic != invokeTopic || e.SchemaVersion != wireVersion || e.QoS != "at-least-once" || e.CapabilityMask != 2048 || e.Timestamp == 0 || !token.MatchString(e.Correlation) || !token.MatchString(e.Session) {
		return false
	}
	if e.TTL != nil {
		now := uint64(time.Now().UnixMilli())
		if *e.TTL == 0 || f.TS > now || now-f.TS > uint64(*e.TTL) {
			return false
		}
	}
	return true
}
func event(req wire, phase, code, summary, result string) ([]byte, error) {
	p := map[string]string{"operation": operationID(), "correlationId": req.Correlation, "phase": phase, "summary": summary}
	if code != "" {
		p["code"] = code
	}
	if result != "" {
		p["result"] = result
	}
	e := wire{Topic: eventTopic, SchemaVersion: wireVersion, Correlation: req.Correlation, Timestamp: req.Timestamp, QoS: "at-least-once", Session: req.Session, CapabilityMask: 2048, Payload: p}
	b, err := json.Marshal(flex{1, e.Timestamp / 1000000, e.Correlation, e.Topic, e})
	if err != nil {
		return nil, err
	}
	return append([]byte{0x7d}, b...), nil
}
func invoke(raw []byte) ([]byte, error) {
	var f flex
	if len(raw) < 2 || raw[0] != 0x7d || exactJSON(raw[1:], &f) != nil || !validWire(f) {
		return nil, errWire
	}
	e := f.Body
	p := e.Payload
	a := e.Arguments
	refuse := func() ([]byte, error) { return event(e, "refused", "invalid_arguments", "No effect prepared.", "") }
	if len(p) != 7 || p["service"] != instrumentID+"@"+version || p["operation"] != operationID() || p["operationVersion"] != operationVersion || p["sessionId"] != e.Session || !token.MatchString(p["corpusId"]) || !token.MatchString(p["sourceDocumentId"]) || !token.MatchString(p["idempotencyKey"]) {
		return refuse()
	}
	if role == "receiver" {
		return receiveGreeting(e, a, refuse)
	}
	if len(a) != 3 || !utf8.ValidString(a["name"]) || utf8.RuneCountInString(a["name"]) < 1 || utf8.RuneCountInString(a["name"]) > 80 {
		return refuse()
	}
	rev, err := strconv.ParseUint(a["fcisStateRevision"], 10, 64)
	if err != nil || strconv.FormatUint(rev, 10) != a["fcisStateRevision"] || rev >= safeInteger {
		return refuse()
	}
	var state struct {
		Count *uint64 `json:"count"`
	}
	if exactJSON([]byte(a["fcisState"]), &state) != nil || state.Count == nil || *state.Count >= safeInteger {
		return refuse()
	}
	count := *state.Count + 1
	b, err := json.Marshal(map[string]any{"result": map[string]any{"greeting": "Hello, " + a["name"] + "!", "count": count}, "expectedStateRevision": rev, "replacementState": map[string]any{"count": count}})
	if err != nil {
		return nil, err
	}
	reply, err := event(e, "prepared", "", "Typed state replacement prepared; no Store mutation claimed.", string(b))
	if err != nil {
		return nil, err
	}
	var fOut flex
	if err = exactJSON(reply[1:], &fOut); err != nil {
		return nil, err
	}
	events, err := json.Marshal([]map[string]any{{"portID": "greeting", "payload": map[string]any{"greeting": "Hello, " + a["name"] + "!", "count": count}}})
	if err != nil {
		return nil, err
	}
	fOut.Body.Payload["portEvents"] = string(events)
	b, err = json.Marshal(fOut)
	if err != nil {
		return nil, err
	}
	return append([]byte{0x7d}, b...), nil
}

func receiveGreeting(e wire, a map[string]string, refuse func() ([]byte, error)) ([]byte, error) {
	if len(a) != 4 || !utf8.ValidString(a["greeting"]) || utf8.RuneCountInString(a["greeting"]) < 1 || utf8.RuneCountInString(a["greeting"]) > 88 {
		return refuse()
	}
	received, err := strconv.ParseUint(a["count"], 10, 64)
	if err != nil || strconv.FormatUint(received, 10) != a["count"] || received > safeInteger {
		return refuse()
	}
	rev, err := strconv.ParseUint(a["fcisStateRevision"], 10, 64)
	if err != nil || strconv.FormatUint(rev, 10) != a["fcisStateRevision"] || rev >= safeInteger {
		return refuse()
	}
	var old struct {
		Received *uint64 `json:"received"`
		Last     *string `json:"last"`
	}
	if exactJSON([]byte(a["fcisState"]), &old) != nil || old.Received == nil || *old.Received >= safeInteger || old.Last == nil {
		return refuse()
	}
	result := map[string]any{"received": *old.Received + 1, "last": a["greeting"]}
	b, err := json.Marshal(map[string]any{"result": result, "expectedStateRevision": rev, "replacementState": result})
	if err != nil {
		return nil, err
	}
	return event(e, "prepared", "", "Typed receiving effect prepared; no Store mutation claimed.", string(b))
}

func inquiry() []byte {
	identity := []byte(instrumentID + "@" + version)
	b := append([]byte{0x7e, 0x7e, 0x0d, 0x72, 1, 0, byte(len(identity))}, identity...)
	return append(b, 0xff, 0, 0)
}
func profileChunks(raw []byte, digest string) ([][]byte, error) {
	if len(raw) < 13 || !bytes.Equal(raw[:6], []byte{0x7e, 0x7e, 0x0d, 0x7c, 1, 2}) || raw[10] != 0 || binary.BigEndian.Uint32(raw[6:10]) == 0 || len(raw) != 13+int(raw[11]) || raw[len(raw)-1] != 0 {
		return nil, errWire
	}
	var header struct {
		Res string `json:"res"`
	}
	if exactJSON(raw[12:len(raw)-1], &header) != nil || header.Res != profileResource {
		return nil, errWire
	}
	data, err := json.Marshal(map[string]any{"identity": instrumentID + "@" + version, "version": version, "displayName": "Example instrument", "role": "synthetic reference", "operations": []string{operationID()}, "invokeTopic": invokeTopic, "traits": []string{"midi-ci-discovery", "property-exchange", "typed-lifecycle"}, "softwarePeer": true, "propertyExchangeResource": profileResource, "manifestSHA256": digest})
	if err != nil {
		return nil, err
	}
	var replies [][]byte
	for off := 0; off < len(data); {
		end := min(off+80, len(data))
		more := "1"
		if end == len(data) {
			more = "0"
		}
		h, e := json.Marshal(map[string]string{"res": profileResource, "total": strconv.Itoa(len(data)), "offset": strconv.Itoa(off), "length": strconv.Itoa(end - off), "more": more})
		if e != nil || len(h) > 255 {
			return nil, errWire
		}
		b := append([]byte{0x7e, 0x7e, 0x0d, 0x7c, 1, 3}, raw[6:10]...)
		b = append(b, 0, byte(len(h)))
		b = append(b, h...)
		b = append(b, byte(end-off))
		b = append(b, data[off:end]...)
		replies = append(replies, b)
		off = end
	}
	return replies, nil
}
func run(r io.Reader, w io.Writer, digest string) error {
	decoded, e := hex.DecodeString(digest)
	if e != nil || len(decoded) != 32 || hex.EncodeToString(decoded) != digest || bytes.Equal(decoded, make([]byte, 32)) || len(instrumentID+"@"+version) > 255 {
		return errWire
	}
	for {
		raw, e := readRecord(r)
		if e == io.EOF {
			return nil
		}
		if e != nil {
			return e
		}
		switch {
		case bytes.Equal(raw, inquiry()):
			reply := bytes.Clone(raw)
			reply[5] = 1
			data := []byte("{\"supported\":1}")
			reply[len(reply)-1] = byte(len(data))
			reply = append(reply, data...)
			if e = writeRecord(w, reply); e != nil {
				return e
			}
		case raw[0] == 0x7e:
			replies, e := profileChunks(raw, digest)
			if e != nil {
				return e
			}
			for _, reply := range replies {
				if e = writeRecord(w, reply); e != nil {
					return e
				}
			}
		case raw[0] == 0x7d:
			reply, e := invoke(raw)
			if e != nil {
				return e
			}
			if e = writeRecord(w, reply); e != nil {
				return e
			}
		default:
			return errWire
		}
	}
}
func main() {
	if e := run(os.Stdin, os.Stdout, os.Getenv("FCIS_MANIFEST_SHA256")); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}
