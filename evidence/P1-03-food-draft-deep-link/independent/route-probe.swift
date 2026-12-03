import Foundation

let exact = "dev.local.fastingapp://open/food-draft"
guard let exactURL = URL(string: exact),
      AppLink(url: exactURL) == .foodDraft else {
    fatalError("Exact route did not resolve")
}
let invalid = [
    "https://open/food-draft",
    "dev.local.fasting-app://open/food-draft",
    "DEV.LOCAL.FASTINGAPP://open/food-draft",
    "dev.local.fastingapp://OPEN/food-draft",
    "dev.local.fastingapp://open./food-draft",
    "dev.local.fastingapp://bad/food-draft",
    "dev.local.fastingapp://[::1]/food-draft",
    "dev.local.fastingapp://credentials:fake@open/food-draft",
    "dev.local.fastingapp://open@elsewhere/food-draft",
    "dev.local.fastingapp://open:443/food-draft",
    "dev.local.fastingapp:///food-draft",
    "dev.local.fastingapp:open/food-draft",
    "dev.local.fastingapp://open",
    "dev.local.fastingapp://open/",
    "dev.local.fastingapp://open/Food-draft",
    "dev.local.fastingapp://open/add-food",
    "dev.local.fastingapp://open//food-draft",
    "dev.local.fastingapp://open/./food-draft",
    "dev.local.fastingapp://open/elsewhere/../food-draft",
    "dev.local.fastingapp://open%00/food-draft",
    "dev.local.fastingapp://open/%66ood-draft",
    "dev.local.fastingapp://open/food%2Ddraft",
    exact + "%FF",
    exact + "%00",
    exact + "/",
    exact + "/other",
    exact + "?",
    exact + "?note=example",
    exact + "?note=one&note=two",
    exact + "#",
    exact + "#food-draft",
    exact + "%3Fnote=encoded",
    exact + " ",
    exact + "💡",
]
var actualURLs = 0
for text in invalid {
    guard let url = URL(string: text) else { continue }
    actualURLs += 1
    guard AppLink(url: url) == nil else { fatalError("Accepted altered route: \(text)") }
}
print("exact route accepted; \(actualURLs) URL objects rejected; \(invalid.count - actualURLs) malformed inputs rejected by Foundation")
let deliveries = (0..<64).map { _ in AppLinkDelivery(link: .foodDraft) }
guard Set(deliveries.map(\.id)).count == deliveries.count,
      deliveries.allSatisfy({ $0.link == .foodDraft }),
      zip(deliveries, deliveries.dropFirst()).allSatisfy({ $0 != $1 }),
      deliveries.first == deliveries.first else {
    fatalError("Identical routes did not retain distinct deliveries")
}
print("64 identical routes produced 64 distinct delivery identities")
