# Switch tint diagnostic (before state-label and outline correction)

Tested 2026-11-29: AppShellView.swift SHA-256
`086bd1545f147263f7cbba459bbc6fe2f2e3089a73c619517d800eb95bb20ccd`.
This revision is diagnostic and is not final acceptance.

The clean existing UI suite passed 4/4; six separate scratch-only probes passed
on a disposable iPhone 17e under actual system appearance, content-size and
Increase Contrast settings. They cover light/dark standard and increased
contrast, plus light/dark largest accessibility text. Captured summaries,
settings, screenshots, geometry traces and probe source are retained here.
The test simulator was successfully deleted and confirmed absent.

Sampled native switch RGB and sRGB contrast ratios:

| Appearance | Increase Contrast | State | Thumb | Track | Row | Thumb / track | Track / row |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Light | Off | Off | #FFFFFF | #C5C5C7 | #FFFFFF | 1.723 | 1.723 |
| Light | Off | On | #FFFFFF | #285B40 | #FFFFFF | 7.893 | 7.893 |
| Dark | Off | Off | #FFFFFF | #5A5A5E | #1C1C1E | 6.865 | 2.478 |
| Dark | Off | On | #FFFFFF | #378C5D | #1C1C1E | 4.141 | 4.109 |
| Light | On | Off | #FFFFFF | #77777C | #FFFFFF | 4.455 | 4.455 |
| Light | On | On | #FFFFFF | #285B40 | #FFFFFF | 7.893 | 7.893 |
| Dark | On | Off | #FFFFFF | #919198 | #242426 | see screenshots | see screenshots |
| Dark | On | On | #FFFFFF | #378C5D | #242426 | see screenshots | see screenshots |

Standard light and dark OFF track/row contrast is below 3:1; reviewer requested
visible localized state and a clear independent boundary. These pixel samples
are not a complete accessibility conformance test and can vary by OS/device.
