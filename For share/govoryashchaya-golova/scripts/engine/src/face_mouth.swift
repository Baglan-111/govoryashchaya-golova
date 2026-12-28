// face_mouth <video> <fps>: как face_eyes_mid плюс открытость рта mo (высота/ширина внутреннего контура губ) для замера синхрона.
import AVFoundation
import Vision
import Foundation
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])); let fps = Double(a[2])!
let maxT = a.count > 3 ? Double(a[3])! : CMTimeGetSeconds(asset.duration)
let gen = AVAssetImageGenerator(asset: asset); gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
func open(_ r: VNFaceLandmarkRegion2D?) -> Double {
    guard let p = r?.normalizedPoints, p.count > 3 else { return -1 }
    let xs = p.map { Double($0.x) }, ys = p.map { Double($0.y) }
    return (ys.max()! - ys.min()!) / max(1e-6, xs.max()! - xs.min()!)
}
var t = 0.0
while t < min(maxT, CMTimeGetSeconds(asset.duration)) {
    if let cg = try? gen.copyCGImage(at: CMTime(seconds: t + 0.5 / fps, preferredTimescale: 6000), actualTime: nil) {
        let req = VNDetectFaceLandmarksRequest()
        try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
        if let f = req.results?.max(by: { $0.boundingBox.width < $1.boundingBox.width }) {
            let b = f.boundingBox, W = Double(cg.width), H = Double(cg.height)
            let l = open(f.landmarks?.leftEye), r = open(f.landmarks?.rightEye), m = open(f.landmarks?.innerLips)
            print(String(format: "{\"t\":%.3f,\"cx\":%.2f,\"cy\":%.2f,\"w\":%.2f,\"eo\":%.4f,\"mo\":%.4f}", t, b.midX * W, (1 - b.midY) * H, b.width * W, (l + r) / 2, m))
        }
    }
    t += 1.0 / fps
}
