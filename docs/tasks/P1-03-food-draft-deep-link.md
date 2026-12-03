# P1-03 Food draft deep link

`P1-03-food-draft-deep-link` starts at `b848aa6` under D046. The lead
implements the route and separate iOS review and testing use the same final
revision. The work contributes native navigation evidence to Q-UX-02 and
Q-A11Y-01.

Register the development URL from D047 and accept only that exact Food draft
route. A cold launch keeps the normal guest welcome before presenting the
editor. A warm open preserves the selected tab, its navigation stack and the
same note used by Today and Add. An open Add chooser uses its existing Food
destination. A link received during an editor or its discard confirmation
preserves that state. Malformed or unsupported variants cause no navigation.
[Product navigation](../product-and-design.md#3-canonical-information-architecture)

Own the app shell, welcome root, shared logging sheet, development link
type, project and generated plist, UI tests, decision and task records, and
the coordinated status and evidence. Verify cold and warm delivery, retained
draft and navigation, rejection of an altered route, and existing shared Add
and Today behavior on the owned iOS simulator. Assistive input on hardware
remains in P10-03. The route opens a session draft with no durable write or
data migration.
