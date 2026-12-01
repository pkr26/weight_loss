import AppKit
import Foundation
let image=NSBitmapImageRep(data:try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1])))!
for y in 485...520 {
 let c=image.colorAt(x:600,y:y)!
 print(y,String(format:"#%02X%02X%02X",Int((c.redComponent*255).rounded()),Int((c.greenComponent*255).rounded()),Int((c.blueComponent*255).rounded())))
}
