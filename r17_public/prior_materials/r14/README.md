# R14 public evidence addendum

This is a restricted-scope public addendum, not a complete executable replication package. It contains aggregate original results, archive inventory and an offline structural measurement script. No upstream source, candidate code, raw benchmark cases, binary dependencies or private archives are redistributed. The archive inventory identifies private evidence by hash; it does not imply public availability.

E01: 20 operations, 240 development and 1000 evaluation cases. Counts are aggregated from archived outcomes; unavailable cases are separate. Python 3.13.18 was used for evaluation. No independent replay was performed.

E03: run `python r14/measure_structure.py PATH_TO_JSS_FE02_3_7_Final.zip` with the original private archive if authorised to access it. The script parses source without executing it. Complexity counts one plus If, IfExp, For, While and comprehension nodes in the count method; recursive sites count attribute calls named count in that method. Behavioural agreement is read from the archived receipt.

The original software in this addendum is MIT licensed; original documentation and aggregate results are CC BY 4.0. No rights are granted over third-party material. Existing repository files are not relicensed by this addendum.
