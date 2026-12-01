# P3-02 standalone running timer view

The native view renders caller-supplied timer states, including elapsed,
remaining, target reached and clock review, with an accessible End action. It
does not start or end a fast itself, invent a target or provide guidance.
Independent [review](../../evidence/P3-02-running-timer-view/independent-review.md)
and [tests](../../evidence/P3-02-running-timer-view/independent-test.md) passed
for synthetic presentation, including actual simulator light/dark, large
text, End callbacks and system Reduce Motion. The view is not connected to the
app; physical VoiceOver, complete localization, persistence and P3 remain open.
