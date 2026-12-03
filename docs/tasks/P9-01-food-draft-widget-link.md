# P9-01 Food draft route from the small Home Screen widget

`P9-01-food-draft-widget-link` starts at `38ce15a` under D048. The lead
owns the widget route. Independent code review and testing use its final
revision. This contributes to `ios.home_widgets`.

Link the existing small widget to the exact development Food draft URL
defined in D047. Share the route with the app's allowlist. Keep widget
content generic and open the existing session draft through normal guest
welcome and navigation. The shared app link is the ready implementation
dependency. A widget tap only opens navigation.
[Existing app route](../handoffs/P1-03-food-draft-deep-link.md)
· [WidgetKit routing](https://developer.apple.com/documentation/widgetkit/linking-to-specific-app-scenes-from-your-widget-or-live-activity)

Own the existing WidgetKit target, shared URL source, app link delivery
type placement, generator and generated project, this brief, handoff and
evidence. Build the app and widget, verify that the shared source and
WidgetKit URL modifier are present, and run cold and warm app URL tests.
Actual Home Screen widget interaction and device checks stay tracked.
There is no data migration or shared-container change.
