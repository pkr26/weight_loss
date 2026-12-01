# P1-03 design tokens and typography

Implement a small reusable native design foundation for the documented original
semantic light/dark palette, spacing and Dynamic Type typography in the product
frontend. Keep it independent of health data and actual product feature claims.
Use the proposed token pairings in docs/product-and-design.md; calculate contrast
for foreground/background combinations used by the component and expose native
semantic typography that scales with Dynamic Type. Add a small native preview or
test fixture, not a new production feature screen.

An independent reviewer must inspect public interfaces, semantic colors,
accessibility and Swift concurrency boundaries. A separate tester must check the
light/dark contrast calculations, clean build and usable Dynamic Type examples.
Do not claim the complete design system, accessibility or phase is verified.
