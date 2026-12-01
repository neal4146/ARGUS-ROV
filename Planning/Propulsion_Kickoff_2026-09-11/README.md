# ARGUS propulsion kickoff package

Completed 11 September 2026 using the planning prompt and SolidWorks addendum.

Start with the [full report PDF](ARGUS_Propulsion_Review.pdf), [Word document](ARGUS_Propulsion_Review.docx) or [browser version](ARGUS_Propulsion_Review.html): decisions, corrected calculations, three-person work plan, week-by-week schedule, full parameter table, macro instructions, manual SolidWorks fallback and engineering defence. [Markdown source](ARGUS_Propulsion_Review.md) is canonical.

| File | Purpose |
|---|---|
| [Decision memo PDF](Decision_Memo.pdf) | One-page four-versus-six decision |
| [Hull interface PDF](Hull_Interface_v1.pdf) | One-page dated provisional mounting/flow interface |
| [Electrical budget PDF](Electrical_Budget_v1.pdf) | Two-page thrust/current, capacity, limits and protection design basis |
| [ARGUS_Propulsion_Layout.bas](ARGUS_Propulsion_Layout.bas) | Complete SolidWorks VBA assembly generator; import into an `.swp` |
| [verify_engineering.py](verify_engineering.py) | Reproducible numerical verification and plots |
| [calculations/results.json](calculations/results.json) | Forces, bounds, power, geometry, checks and source hashes |
| [calculations/thrust_current.csv](calculations/thrust_current.csv) | Manufacturer data and voltage interpolations |
| [Sources.md](Sources.md) | Direct primary sources and limitations |

The macro inserts your actual parts, fixes their placement, prints read-back coordinates/force vectors, and saves a uniquely named assembly **when you run it in SolidWorks**. Set `FOUR_THRUSTER_VARIANT=True` for the correct four-motor option. Source-part axes/origins are explicitly assumed and need checking in SolidWorks; this environment could not run or compile the native macro. No `.SLDASM` has been fabricated or falsely labelled as tested.

From the project root, reproduce calculations with:

```powershell
python -m pip install numpy scipy openpyxl matplotlib
python Planning\Propulsion_Kickoff_2026-09-11\verify_engineering.py
```

Files in `evidence/local_context/` are extracted context from existing Office/PDF documents; `tools/extract_context.py` rebuilds those using OpenPyXL and PyMuPDF. It does not modify the originals. Manufacturer data and the inspected ArduSub source snapshot are retained in `evidence/`.

Each handoff also has `.md`, `.html` and `.docx` versions. `tools/render_deliverables.py` regenerates formatted versions using installed PyMuPDF and python-docx, and checks that the Hull PDF is one page. Numerical and artifact checks are recorded in [Verification.md](Verification.md).
