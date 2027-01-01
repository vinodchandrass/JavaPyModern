# JavaPyModern v1.2.0 replication addendum

This is a restricted public subset of the R17 review archive, not a complete standalone replication package. Preserve the earlier v1.1.0 release. No new DOI has been assigned.

LG4 contains the original measurement script, receipt and derived structural metrics for 12 candidates. The original script has hard-coded Windows paths and writes outputs; do not run over archived results. Pylint 4.2.1, Radon 6.0.1, Python 3.11.18. No explicit rcfile; effective auto-discovered settings were not archived.

FE03: use prior_materials as the working directory for the nested r14_replay and r14_reproduction instructions. The author reported PASS_CLASSIFIER_CONFUSION_REPLAY 144; this compares confusion matrices, not probability-level equivalence. Original PROMISE inputs and PMD distribution are external prerequisites.

Historical: the author reported byte-identical case_results.csv and development_decisions.json from the separate public replay runner. The runner requires the exact frozen candidate files and manifests from the private archive; these are withheld here pending rights confirmation. Original signed authorization records are also withheld. The public runner is not a sandbox. Use only a disposable isolated VM. The historical replay compares against frozen Java outputs, not a regenerated oracle.

The independent evaluation includes derived counts and scripts, not raw candidates, prompts or oracle data. Full standalone replay and complete R3.9 compliance are not established. The historical Commons Lang expected commit baa862fd56639d834705c19aa7c62d2d1126a799 differs from recovered revision dd2c9e85784b288c7507c3736818040b3b457842. Exact historical source lineage remains unresolved.

Licensing: original author-developed software is offered under MIT and original documentation and aggregate results under CC BY 4.0, subject to the author's approved policy. No third-party rights are granted. Raw candidate code, upstream source excerpts, raw oracle inputs/outputs, private records and raw diagnostic text are excluded pending rights confirmation. Existing upstream materials in the repository are not reviewed or relicensed by this addendum.
