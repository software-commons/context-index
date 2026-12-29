# Offline development checks

These are synthetic development inputs only. The Context validation job uses Python 3.12 and the exact standard and reader commits below. Use fresh output paths. From the index root with separate clean checkouts of software-commons/.github at 2db0a594e7dbc50c62659c9e306e9c2e3c48a0da and software-commons/commons-engine at a86b40ced8a6c064b47033a14bcfcbd16f16a35f, run in an isolated environment with the pinned wheels available.

~~~sh
python -m pip install --no-index --find-links ../wheels -r ../.github/tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-build-isolation --no-deps ../commons-engine
python -I -B tools/validate.py
python -B -m unittest discover -s tests -v
python -B tools/fixture.py ../first
python -B tools/fixture.py ../second
diff -r ../first ../second
python -I -B ../.github/tools/qualification/knowledge.py ../first/package ../first/cases.json --fixture
python -I -B tools/offline.py ../first/package
~~~

Run the evidence validator separately from a checkout of software-commons/.github at ab26f278422772f2d9e5d4dd016407d14372a710 with its requirements installed.

~~~sh
python -I -B ../policy/tools/sces/validate.py --repo . --repository software-commons/context-index
~~~

The two editions reuse X1. Search returns both. Lookup by test/jobs/old/X1 returns the original cohort and two forward candidates. The new X1 preserves the roster and size interval but lacks a verified assistive condition. The offline client prints the per-condition traces. Vary experience to novice in the lab to contradict the original requirement. Omit geography to leave that dimension unresolved. Match means eligible for consideration only.

Rules use exact string equality and half-open integer intervals. Day means UTC days since 1970-01-01. The size basis includes the organizational unit, measure and period. Overlap applies only to contiguous roster intervals in a common frame. No distinct-user summation operation is exposed. Filter requires complete scenario inputs. Use explain for partial requests. A disputed record can make the full filter trace conflicting even when other records match. Inspect the three result lists separately.

This fixture profile assigns one identity per owner, scheme, edition and code. Parents must belong to the same classification edition. The offline demonstration withholds retired populations and those with withdrawn, disputed or insufficient evidence. It accepts provisional data for demonstration only and includes the status and evidence trace in each response.

The fixture ledger binds synthetic row digests locally. It has no selected SCES claims. The four categories per operation exercise the verifier interface. Some structural cases use empty relationships or incomplete records. Lookup expectations are written separately from the projection. They do not constitute independent operation review. Production requires original-source oracles, the protected knowledge caller with a real active report digest, and a separate approval decision. Never promote these fixtures.
