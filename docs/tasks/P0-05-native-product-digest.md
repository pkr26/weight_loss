# P0-05 native product digest replay

Replay MutantKit 1.3.2's product digest on the retained pre-test
baseline clone. Use its exact SHA-256-pinned source archive and
compile the upstream hasher with Xcode 27.2 build `27B52`.
Use the original workspace recorded by the approved capture for
absolute path normalization. Verify every retained product file
against the capture before computing the semantic digest.
[Baseline capture](../handoffs/P0-05-native-confirmed-campaign.md)
· [Upstream product digest](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/AppleBuildAdapters/AdapterSupport.swift#L148-L227)

Publish the computed digest and exact input digests. Fail when a
supplied engine digest differs. Independent code review and testing
must agree on the same revision. Replay a cold stock capture and
reject modified source, product bytes, aliased inputs, and a wrong
expected digest. A terminal baseline still requires matching the
captured paths, run and test evidence before admission.
