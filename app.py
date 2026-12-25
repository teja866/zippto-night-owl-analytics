"""
Root entrypoint for Streamlit Community Cloud and `streamlit run app.py`.

All dashboard UI, theme CSS, and Plotly helpers live inside `streamlit/`:
- `streamlit/app.py`
- `streamlit/dashboard_theme.py`
"""

from pathlib import Path
import runpy

runpy.run_path(
    str(Path(__file__).resolve().parent / "streamlit" / "app.py"),
    run_name="__main__",
)
