import AppKit
import Foundation
let image = NSBitmapImageRep(data: try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))!
for (name, x0, x1, y0, y1) in [("gear",980,1130,140,280),("selected-tab",700,985,2285,2460)] {
 var counts:[String:Int]=[:]
 for y in y0..<y1 { for x in x0..<x1 {
  let c=image.colorAt(x:x,y:y)!;let hex=String(format:"%02X%02X%02X",Int((c.redComponent*255).rounded()),Int((c.greenComponent*255).rounded()),Int((c.blueComponent*255).rounded()))
  counts[hex,default:0] += 1
 }}
 print(name,counts.sorted{$0.value > $1.value}.prefix(12).map{"#\($0.key):\($0.value)"}.joined(separator:" "))
}
