import AppKit
import Foundation
let image=NSBitmapImageRep(data:try Data(contentsOf: URL(fileURLWithPath:CommandLine.arguments[1])))!
let on=CommandLine.arguments[2] == "on"
for (label,x,y) in [("track",on ? 900 : 1040,537),("thumb",on ? 1000 : 930,537),("row",800,537)] {
 let c=image.colorAt(x:x,y:y)!
 print(label,String(format:"#%02X%02X%02X",Int((c.redComponent*255).rounded()),Int((c.greenComponent*255).rounded()),Int((c.blueComponent*255).rounded())))
}
