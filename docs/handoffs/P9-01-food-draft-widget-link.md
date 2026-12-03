# P9-01 Food draft route from the small Home Screen widget

The small Home Screen widget presents Log food and uses the shared D047
development URL. The app handles it through its existing allowlist, guest
welcome and session draft. WidgetKit supplies navigation to the containing
app through `widgetURL`.
[Widget code](../../frontend/Apps/iOS/FastingWidgets/FastingWidgets.swift)
· [App URL](../../frontend/Apps/iOS/FastingApp/AppLink.swift)
· [Apple WidgetKit routing](https://developer.apple.com/documentation/widgetkit/linking-to-specific-app-scenes-from-your-widget-or-live-activity)

Separate code review and testing approved
`f24b9face9033c3aee95bd09d444ee2afca2b8d9`. Both builds verified the embedded
widget and shared URL, then passed the cold and warm app receiver cases on
separate iPhone 17e simulators. The independent host probe rejected 34 altered
URLs. Raw results remain available locally in `raw`.
[Implementation checks](../../evidence/P9-01-food-draft-widget-link/implementation-checks.json)
· [Code review](../../evidence/P9-01-food-draft-widget-link/independent-review.json)
· [Independent test](../../evidence/P9-01-food-draft-widget-link/independent-test.json)

Home Screen widget tap behavior, signed-device checks, shared timer snapshots
and other widget families retain their acceptance work. There is no data
migration.
