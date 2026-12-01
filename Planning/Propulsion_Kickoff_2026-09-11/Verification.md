# Verification record

11 September 2026 · Completed checks, with explicit limits.

- Numerical checker passed for the prompt assumptions, published 16 V endpoints, interpolated 14.8 V endpoints, and proposed initial 1300–1700 μs endpoints.
- Independent linear programmes agree with closed-form pure-axis force/moment bounds; six-layout rank is 5 and corrected four-layout rank is 4.
- A derived stock-mixer permutation has the intended unsaturated physical-axis signs.
- Eighteen rigid-transform cases passed, including nonzero source datum offsets and alternative source axes.
- Macro placement constants match the analysis; all 16 transform array entries are explicitly assigned; procedure names are unique and Sub/Function blocks balance. This is a structural inspection, not VBA compilation.
- 27 relative document links resolve; all generated Word files passed ZIP-integrity checks.
- PDFs reopen successfully, contain the expected report sections and have no text outside the checked page inset.
- Decision memo and Hull interface PDFs are each exactly one page; Electrical budget is two pages; full report is fourteen pages.
- Representative report pages, the Hull sheet and the layout plot were visually inspected. Original project documents/parts were not edited.

Runtime environment: Python 3.14; NumPy 2.4.3; SciPy 1.17.1; OpenPyXL 3.1.5; Matplotlib 3.10.8. PyMuPDF and python-docx generated formatted artifacts.

Not verified: VBA compilation/execution inside SolidWorks, local source-part axis/reference/clocking calibration, imported-body interference, pressure integrity, electrical protection selection, SITL or real firmware configuration, and any physical thrust/thermal/pool result. The macro is ready to import with explicit source datum assumptions; no native assembly binary has been claimed.

Machine-readable detail: [numerical results](calculations/results.json), [artifact checks](calculations/package_verification.json), [render counts](calculations/render_verification.json).

## Retained source hashes

- `AP_Motors6DOF.cpp`: `885259c78ae4e2e9fa770067494e2f4d1f04956f6c6f2975873f2edfe7260b32`
- `local_inventory.json`: `6bd3be95abff7ac166f1672028edd285f96fd3bab9f4dece39b77b48d0045100`
- `T200-Public-Performance-Data-10-20V-September-2019.xlsx`: `1399b76df7a176cfbb08760c11731199053336e7d92182dece11824c73285085`
