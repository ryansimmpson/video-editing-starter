import Foundation
import Vision
import AppKit
// refscan <out.json> [--no-text] images...   Faces and text lines for study.py (Apple Vision, on-device).
// Per image: {file, w, h, faces: [[x, y, w, h]], text: [{t, r: [x, y, w, h], c}]}: fractions of the image, top-left origin.
// Compile without -parse-as-library (top-level code): swiftc -O refscan.swift -o refscan
let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: refscan <out.json> [--no-text] images..."); exit(1) }
var files = Array(a.dropFirst(2)), doText = true
if files.first == "--no-text" { doText = false; files.removeFirst() }
func frac(_ r: CGRect) -> [Double] {
  [r.minX, 1 - r.maxY, r.width, r.height].map { (v: CGFloat) -> Double in (Double(v) * 10000).rounded() / 10000 }
}

var out: [[String: Any]] = []
for f in files {
  guard let im = NSImage(contentsOfFile: f), let cg = im.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    out.append(["file": f, "error": "unreadable"]); continue
  }
  let faces = VNDetectFaceRectanglesRequest()
  let text = VNRecognizeTextRequest()
  text.recognitionLevel = .accurate
  text.usesLanguageCorrection = false          // keep the words as drawn; captions are often fragments
  try? VNImageRequestHandler(cgImage: cg, options: [:]).perform(doText ? [faces, text] : [faces])
  let fs = (faces.results ?? []).map { frac($0.boundingBox) }
  let ts: [[String: Any]] = doText ? (text.results ?? []).compactMap { o in
    guard let c = o.topCandidates(1).first else { return nil }
    return ["t": c.string, "r": frac(o.boundingBox), "c": (Double(c.confidence) * 100).rounded() / 100]
  } : []
  out.append(["file": f, "w": cg.width, "h": cg.height, "faces": fs, "text": ts])
}
try JSONSerialization.data(withJSONObject: out, options: []).write(to: URL(fileURLWithPath: a[1]))
