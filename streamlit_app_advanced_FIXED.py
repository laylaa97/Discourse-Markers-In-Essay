
import streamlit as st
import re
import json
import matplotlib.pyplot as plt

st.set_page_config(page_title="Advanced Discourse Marker Analyzer", layout="wide")

DISCOURSE_DB = {
    "however": {"type": "contrast", "function": "Shows contrast or exception."},
    "although": {"type": "contrast", "function": "Introduces a concession."},
    "on the other hand": {"type": "contrast", "function": "Presents an alternative viewpoint."},
    "furthermore": {"type": "addition", "function": "Adds more supporting info."},
    "moreover": {"type": "addition", "function": "Adds emphasis and support."},
    "for example": {"type": "example", "function": "Introduces an example."},
    "for instance": {"type": "example", "function": "Introduces an illustration."},
    "because": {"type": "cause", "function": "Shows reason."},
    "therefore": {"type": "result", "function": "Shows result."},
}

DISCOURSE_DB = {k.lower(): v for k,v in DISCOURSE_DB.items()}

def find_markers(text):
    text_low = text.lower()
    found = {}
    for marker in sorted(DISCOURSE_DB.keys(), key=lambda x: -len(x)):
        pattern = r"\b" + re.escape(marker) + r"\b"
        matches = list(re.finditer(pattern, text_low))
        if matches:
            found[marker] = {
                "count": len(matches),
                "info": DISCOURSE_DB[marker],
                "positions": [m.span() for m in matches]
            }
    return found

def highlight(text, markers):
    text_low = text.lower()
    offset = 0
    for m in sorted(markers.keys(), key=lambda x: -len(x)):
        info = markers[m]["info"]
        title = f"{m} — {info['type']} — {info['function']}"
        pattern = r"\b" + re.escape(m) + r"\b"
        for match in re.finditer(pattern, text_low):
            start, end = match.span()
            start += offset
            end += offset
            original = text[start:end]
            replacement = f"<span style='background:#ffff99' title='{title}'>{original}</span>"
            text = text[:start] + replacement + text[end:]
            offset += len(replacement) - len(original)
    return text

st.title("Advanced Discourse Marker Analyzer")

essay = st.text_area("Paste essay", height=300)

if st.button("Analyze"):
    markers = find_markers(essay)
    st.subheader("Detected Markers")
    for m, info in markers.items():
        st.write(f"- **{m}** ({info['info']['type']}): {info['count']} time(s)")

    if markers:
        st.subheader("Highlighted Essay")
        st.markdown(highlight(essay, markers), unsafe_allow_html=True)

    st.subheader("Download Results")
    export = json.dumps(markers, indent=2)
    st.download_button("Download JSON", export, "markers.json")
