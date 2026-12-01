import CoreGraphics
import CryptoKit
import Foundation
import ImageIO

struct ContrastError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

struct AttachmentGroup: Decodable {
    let attachments: [Attachment]
}

struct Attachment: Decodable {
    let suggestedHumanReadableName: String
    let exportedFileName: String
}

struct Geometry: Decodable {
    let windowWidth: Double
    let windowHeight: Double
    let targets: [Target]
}

struct Target: Codable {
    let key: String
    let label: String
    let x: Double
    let y: Double
    let width: Double
    let height: Double
}

struct Region: Encodable {
    let minX: Int
    let minY: Int
    let maxX: Int
    let maxY: Int
}

struct ColorWitness: Encodable {
    let color: String
    var count: Int
    let x: Int
    let y: Int
    let luminance: Double
}

struct Measurement: Encodable {
    let target: Target
    let image: String
    let imageSHA256: String
    let imageWidth: Int
    let imageHeight: Int
    let region: Region
    let solidBackground: ColorWitness
    let solidGlyph: ColorWitness
    let contrast: Double
    let minimumContrast: Double
    let meetsMinimum: Bool
}

struct SRGBCanvas {
    let imageWidth: Int
    let imageHeight: Int
    let imageSHA256: String
    let bytes: [UInt8]

    init(url: URL) throws {
        let sourceData = try Data(contentsOf: url)
        guard let source = CGImageSourceCreateWithData(sourceData as CFData, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
              let sRGB = CGColorSpace(name: CGColorSpace.sRGB)
        else { throw ContrastError("Cannot decode the screenshot and convert it to sRGB: \(url.path)") }
        imageWidth = image.width
        imageHeight = image.height
        imageSHA256 = SHA256.hash(data: sourceData).map { String(format: "%02x", $0) }.joined()
        let width = image.width
        let height = image.height
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        try pixels.withUnsafeMutableBytes { data in
            let options = CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
            guard let context = CGContext(data: data.baseAddress, width: width, height: height,
                                          bitsPerComponent: 8, bytesPerRow: width * 4,
                                          space: sRGB, bitmapInfo: options)
            else { throw ContrastError("Cannot make an sRGB image context") }
            context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        }
        bytes = pixels
    }

    func stableColors(in region: Region) -> [ColorWitness] {
        var counts: [UInt32: ColorWitness] = [:]
        for y in (region.minY + 1)..<(region.maxY - 1) {
            for x in (region.minX + 1)..<(region.maxX - 1) {
                let center = pixel(x: x, y: y)
                guard center & 255 == 255,
                      pixel(x: x - 1, y: y) == center, pixel(x: x + 1, y: y) == center,
                      pixel(x: x, y: y - 1) == center, pixel(x: x, y: y + 1) == center
                else { continue }
                if counts[center] == nil {
                    counts[center] = ColorWitness(color: String(format: "#%06X", center >> 8), count: 0,
                                                  x: x, y: y, luminance: relativeLuminance(center >> 8))
                }
                counts[center]?.count += 1
            }
        }
        return counts.values.sorted {
            $0.count == $1.count ? $0.color < $1.color : $0.count > $1.count
        }
    }

    private func pixel(x: Int, y: Int) -> UInt32 {
        let offset = (y * imageWidth + x) * 4
        return UInt32(bytes[offset]) << 24 | UInt32(bytes[offset + 1]) << 16
            | UInt32(bytes[offset + 2]) << 8 | UInt32(bytes[offset + 3])
    }
}

func relativeLuminance(_ rgb: UInt32) -> Double {
    func linear(_ component: UInt32) -> Double {
        let normalized = Double(component) / 255
        return normalized <= 0.04045 ? normalized / 12.92 : pow((normalized + 0.055) / 1.055, 2.4)
    }
    return 0.2126 * linear((rgb >> 16) & 255) + 0.7152 * linear((rgb >> 8) & 255) + 0.0722 * linear(rgb & 255)
}

let textKeys: Set<String> = [
    "endLabel", "foodAction", "todayExplanation", "endOutcome", "keepAction", "saveAction", "draftExplanation",
    "historyExplanation", "returnEndAction", "missingExplanation", "knownZeroExplanation",
]
let buttonKeys: Set<String> = ["endLabel", "foodAction", "keepAction", "saveAction", "returnEndAction", "addIcon"]

func measure(_ target: Target, geometry: Geometry, canvas: SRGBCanvas, image: String) throws -> Measurement {
    let horizontal = Double(canvas.imageWidth) / geometry.windowWidth
    let vertical = Double(canvas.imageHeight) / geometry.windowHeight
    guard horizontal.isFinite, vertical.isFinite, horizontal > 0,
          abs(horizontal - vertical) <= 0.01,
          [target.x, target.y, target.width, target.height].allSatisfy(\.isFinite),
          target.x >= 0, target.y >= 0, target.width > 0, target.height > 0,
          target.x + target.width <= geometry.windowWidth + 0.01,
          target.y + target.height <= geometry.windowHeight + 0.01
    else { throw ContrastError("Invalid or mismatched screenshot geometry for \(target.key)") }
    let isButton = buttonKeys.contains(target.key)
    let trimX = isButton ? min(32, target.width * horizontal * 0.12) : 0
    let trimY = isButton ? target.height * vertical * 0.21 : 0
    let region = Region(
        minX: Int(ceil(target.x * horizontal + trimX)), minY: Int(ceil(target.y * vertical + trimY)),
        maxX: Int(floor((target.x + target.width) * horizontal - trimX)),
        maxY: Int(floor((target.y + target.height) * vertical - trimY))
    )
    guard region.maxX - region.minX > 4, region.maxY - region.minY > 4,
          region.maxX <= canvas.imageWidth, region.maxY <= canvas.imageHeight
    else { throw ContrastError("Invalid glyph region for \(target.key)") }
    let candidates = canvas.stableColors(in: region)
    let area = (region.maxX - region.minX) * (region.maxY - region.minY)
    guard candidates.count >= 2, candidates[0].count > area / 2, candidates[1].count >= 20,
          candidates.count == 2 || candidates[2].count * 3 < candidates[1].count
    else { throw ContrastError("Ambiguous solid fill or glyph in \(target.key), \(image)") }
    let background = candidates[0]
    let foreground = candidates[1]
    let high = max(background.luminance, foreground.luminance)
    let low = min(background.luminance, foreground.luminance)
    let contrast = (high + 0.05) / (low + 0.05)
    let minimum = target.key == "addIcon" ? 3.0 : 4.5
    return Measurement(target: target, image: image, imageSHA256: canvas.imageSHA256,
                       imageWidth: canvas.imageWidth, imageHeight: canvas.imageHeight, region: region,
                       solidBackground: background, solidGlyph: foreground, contrast: contrast,
                       minimumContrast: minimum, meetsMinimum: contrast >= minimum)
}

func run(directory: URL) throws -> [Measurement] {
    let decoder = JSONDecoder()
    let manifest = directory.appendingPathComponent("manifest.json")
    let groups = try decoder.decode([AttachmentGroup].self, from: Data(contentsOf: manifest))
    let attachments = groups.flatMap(\.attachments)
    var paths: [String: String] = [:]
    for attachment in attachments where attachment.suggestedHumanReadableName.hasPrefix("contrast-") {
        let name = attachment.suggestedHumanReadableName.split(separator: "_", maxSplits: 1).first.map(String.init) ?? ""
        guard paths[name] == nil, attachment.exportedFileName == URL(fileURLWithPath: attachment.exportedFileName).lastPathComponent
        else { throw ContrastError("Duplicate or invalid contrast attachment \(name)") }
        paths[name] = attachment.exportedFileName
    }
    let screens = ["today", "end-outcome", "food", "history", "missing", "known-zero"]
    var observations: [Measurement] = []
    for screen in screens {
        guard let geometryFile = paths["contrast-geometry-\(screen)"], let image = paths["contrast-screen-\(screen)"]
        else { throw ContrastError("Missing contrast capture \(screen)") }
        let geometry = try decoder.decode(Geometry.self, from: Data(contentsOf: directory.appendingPathComponent(geometryFile)))
        let canvas = try SRGBCanvas(url: directory.appendingPathComponent(image))
        for target in geometry.targets {
            observations.append(try measure(target, geometry: geometry, canvas: canvas, image: image))
        }
    }
    let keys = observations.map(\.target.key)
    guard Set(keys) == textKeys.union(["addIcon"]), Set(keys).count == keys.count
    else { throw ContrastError("Incomplete or duplicate sample targets") }
    return observations
}

do {
    guard CommandLine.arguments.count == 2 else { throw ContrastError("Usage: MeasureRouteContrast <xcresult-export-directory>") }
    let measurements = try run(directory: URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true))
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    let data = try encoder.encode(measurements)
    FileHandle.standardOutput.write(data)
    FileHandle.standardOutput.write(Data([10]))
    exit(measurements.allSatisfy(\.meetsMinimum) ? 0 : 1)
} catch {
    FileHandle.standardError.write(Data("\(error)\n".utf8))
    exit(2)
}
