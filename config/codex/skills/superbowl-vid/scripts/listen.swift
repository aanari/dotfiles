// listen.swift <audio.wav> [window seconds]: Apple's built-in sound classifier (about 300 everyday sound classes) over
// the file, one line per window: start time, then the top classes with their confidence. A machine listener, used
// because the person running this check cannot hear. It says WHAT KIND of sound is there, not whether it is good.
import AVFoundation
import Foundation
import SoundAnalysis

final class Obs: NSObject, SNResultsObserving {
  func request(_ request: SNRequest, didProduce result: SNResult) {
    guard let r = result as? SNClassificationResult else { return }
    let top = r.classifications.prefix(6).filter { $0.confidence >= 0.08 }
      .map { "\($0.identifier)=\(String(format: "%.2f", $0.confidence))" }.joined(separator: " ")
    print(String(format: "%6.2f", r.timeRange.start.seconds), top)
  }
  func request(_ request: SNRequest, didFailWithError error: Error) { FileHandle.standardError.write("ERR \(error)\n".data(using: .utf8)!) }
  func requestDidComplete(_ request: SNRequest) {}
}

let args = CommandLine.arguments
guard args.count >= 2 else { print("usage: listen.swift <audio.wav> [window seconds]"); exit(2) }
let window = args.count >= 3 ? (Double(args[2]) ?? 1.0) : 1.0
do {
  let analyzer = try SNAudioFileAnalyzer(url: URL(fileURLWithPath: args[1]))
  let request = try SNClassifySoundRequest(classifierIdentifier: .version1)
  request.windowDuration = CMTimeMakeWithSeconds(window, preferredTimescale: 48_000)
  request.overlapFactor = 0.0
  let obs = Obs()
  try analyzer.add(request, withObserver: obs)
  analyzer.analyze()
} catch { FileHandle.standardError.write("ERR \(error)\n".data(using: .utf8)!); exit(1) }
