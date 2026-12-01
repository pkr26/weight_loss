import AppKit
import Foundation
let files = ["light": "/tmp/p1-design-independent.9kPCeL/attachments/99F970B0-20B1-452F-BDE3-FBA60D5EAE90.png", "dark": "/tmp/p1-design-independent.9kPCeL/attachments/7390C234-B871-429A-9485-176986388FDE.png"]
let points = [("background", 10, 1500), ("surface", 200, 550), ("accent", 200, 900), ("accentSubtle", 200, 1110)]
for name in ["light", "dark"] {
 let data = try Data(contentsOf: URL(fileURLWithPath: files[name]!))
 let bitmap = NSBitmapImageRep(data: data)!
 for (token,x,y) in points {
  let color = bitmap.colorAt(x:x,y:y)!
  print("\(name) \(token) #\(String(format: "%02X%02X%02X", Int((color.redComponent*255).rounded()), Int((color.greenComponent*255).rounded()), Int((color.blueComponent*255).rounded())))")
 }
}
