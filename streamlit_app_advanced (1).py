import streamlit as st
import re
import json
from datetime import datetime
import matplotlib.pyplot as plt
from collections import Counter
import html

st.set_page_config(page_title="Discourse Marker Doctor ✨", layout="wide")

# ------------------------------
# Discourse marker database (expandable)
# ------------------------------
DISCOURSE_DB = {
    "however": {"type": "contrast", "function": "Shows contrast or exception."},
    "but": {"type": "contrast", "function": "Connects contrasting ideas; informal."},
    "although": {"type": "contrast", "function": "Introduces a concession or contrast."},
    "on the other hand": {"type": "contrast", "function": "Presents an alternative viewpoint."},
    "in contrast": {"type": "contrast", "function": "Explicitly contrasts two points."},
    "nevertheless": {"type": "contrast", "function": "Shows contrast despite facts."},
    "instead": {"type": "contrast", "function": "Suggests an alternative action or idea."},
    "furthermore": {"type": "addition", "function": "Adds more information to support a point."},
    "moreover": {"type": "addition", "function": "Adds emphasis or another supporting point."},
    "in addition": {"type": "addition", "function": "Introduces additional information."},
    "besides": {"type": "addition", "function": "Adds an additional supporting idea."},
    "for example": {"type": "example", "function": "Introduces an example or illustration."},
    "for instance": {"type": "example", "function": "Introduces an example or illustration."},
    "such as": {"type": "example", "function": "Lists examples or specifics."},
    "because": {"type": "cause", "function": "Shows reason or cause."},
    "since": {"type": "cause", "function": "Provides a reason or justification."},
    "because of": {"type": "cause", "function": "Indicates cause or reason."},
    "therefore": {"type": "result", "function": "Shows consequence or result."},
    "thus": {"type": "result", "function": "Indicates a logical result or conclusion."},
    "as a result": {"type": "result", "function": "Indicates consequence."},
    "consequently": {"type": "result", "function": "Indicates consequence or effect."},
    "first": {"type": "sequence", "function": "Shows order or first point."},
    "second": {"type": "sequence", "function": "Shows order or second point."},
    "finally": {"type": "sequence", "function": "Indicates final point or summary."},
    "in conclusion": {"type": "summary", "function": "Summarizes or concludes the argument."},
    "to sum up": {"type": "summary", "function": "Summarizes the main points."},
    "on the whole": {"type": "summary", "function": "Gives an overall judgement or summary."},
    "meanwhile": {"type": "time", "function": "Shows events happening at the same time."},
    "later": {"type": "time", "function": "Indicates a later time."},
    "in other words": {"type": "rephrase", "function": "Restates an idea in different words."},
    "as a matter of fact": {"type": "emphasis", "function": "Gives emphasis or certainty."},
    "indeed": {"type": "emphasis", "function": "Strengthens an assertion."},
    "on the contrary": {"type": "contrast", "function": "Opposes or disagrees."},
    "additionally": {"type": "addition", "function": "Adds further information."},
    "similarly": {"type": "addition", "function": "Shows similarity between ideas."},
}

# normalize keys
DISCOURSE_DB = {k.lower(): v for k, v in DISCOURSE_DB.items()}

# helper: sentence splitter (keeps punctuation)
def sentence_split(text):
    # split on sentence-end punctuation but keep it
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]

# find markers with sentence context and character positions
def find_markers(text):
    text_lower = text.lower()
    markers = sorted(DISCOURSE_DB.keys(), key=lambda s: -len(s))  # longer first
    found = {}
    for m in markers:
        # word boundary aware (handles punctuation)
        pattern = r'\\b' + re.escape(m) + r'\\b'
        for match in re.finditer(pattern, text_lower):
            start, end = match.span()
            # find the sentence containing this match
            # naive search: use sentence_split positions
            sentences = sentence_split(text)
            sent_text = ""
            sent_index = None
            cum = 0
            for i, s in enumerate(sentences):
                cum += len(s) + 1  # approximate (space)
                if start < cum:
                    sent_text = s
                    sent_index = i
                    break
            if m not in found:
                found[m] = {"count": 0, "occurrences": [], "info": DISCOURSE_DB[m]}
            found[m]["count"] += 1
            found[m]["occurrences"].append({"start": start, "end": end, "sentence": sent_text, "sent_index": sent_index})
    return found

# highlight markers in text with HTML <mark> and small tooltip
def highlight_text(text, markers_found):
    esc = html.escape(text)
    # Work on a lowercase copy for matching, but preserve original for slicing
    text_lower = text.lower()
    highlights = []
    # Gather spans to replace (start,end,label)
    spans = []
    markers = sorted(markers_found.keys(), key=lambda s: -len(s))
    for m in markers:
        pattern = r'\\b' + re.escape(m) + r'\\b'
        for match in re.finditer(pattern, text_lower):
            s, e = match.span()
            spans.append((s, e, m))
    # merge and sort spans, avoid overlapping issues
    spans = sorted(spans, key=lambda x: x[0])
    out = []
    last = 0
    for s, e, m in spans:
        # append text before
        out.append(esc[last:s])
        snippet = esc[s:e]
        info = markers_found[m]["info"]
        title = f\"{m} — {info['type']} — {info['function']}\"
        # small colored mark with tooltip
        mark_html = f'<mark title=\"{html.escape(title)}\">{snippet}</mark>'
        out.append(mark_html)
        last = e
    out.append(esc[last:])
    return "".join(out)

# feedback generation
def give_feedback(text, essay_type):
    markers_found = find_markers(text)
    sentences = sentence_split(text)
    word_count = len(text.split())
    total_markers = sum(v["count"] for v in markers_found.values())
    unique_markers = len(markers_found)

    feedback = []
    # length
    if word_count < 150:
        feedback.append("Your essay is quite short — consider expanding your ideas with examples and explanations.")
    elif word_count > 1000:
        feedback.append("Your essay is long — ensure paragraphs stay focused and transitions remain varied.")
    else:
        feedback.append("Essay length looks reasonable for classroom tasks.")

    # marker presence
    if total_markers == 0:
        feedback.append("No obvious discourse markers detected. Add transitions like 'however', 'for example', or 'therefore'.")
    else:
        feedback.append(f"I found {total_markers} discourse marker uses across {unique_markers} unique marker types.")

    # type-specific suggestions
    if essay_type == "Argumentative":
        if not any(k in markers_found for k in ("therefore","thus","consequently")):
            feedback.append("Argumentative essays benefit from result markers (e.g., 'therefore', 'thus') to link evidence and claims.")
        else:
            feedback.append("Good — you used result markers to support conclusions.")
    elif essay_type == "Narrative":
        if not any(k in markers_found for k in ("meanwhile","later","then","afterwards")):
            feedback.append("Narrative essays often use time markers to sequence events. Try 'meanwhile' or 'later'.")
    elif essay_type == "Expository":
        if not any(k in markers_found for k in ("first","second","in addition","moreover")):
            feedback.append("Expository writing benefits from clear organizational markers like 'first', 'in addition', 'in conclusion'.")
    elif essay_type == "Descriptive":
        feedback.append("Descriptive essays can use additive and example markers (e.g., 'for example', 'such as') to layer detail.")

    # variety/overuse
    overused = [m for m, v in markers_found.items() if v["count"] > 3]
    if overused:
        feedback.append(f"Watch out for overuse of: {', '.join(overused)}. Try synonyms to vary your transitions.")

    # paragraph suggestions
    paras = [p for p in text.split("\\n\\n") if p.strip()]
    if len(paras) > 1 and not any(p.strip().split()[0].lower() in ("first","second","third","finally","in","however","moreover") for p in paras[:3]):
        feedback.append("Consider using opening signals (e.g., 'First', 'In addition') at the start of paragraphs to guide the reader.")

    # detailed marker explanations
    marker_explanations = []
    for m, info in markers_found.items():
        explanation = info["info"]["function"]
        marker_explanations.append(f\"{m} — {info['count']} time(s) — {explanation}\")

    # sentence-level tips: look for sentences that are long and lack markers
    sentence_tips = []
    for i, s in enumerate(sentences):
        words = s.split()
        if len(words) > 40 and not any(re.search(r'\\b' + re.escape(k) + r'\\b', s.lower()) for k in ("however","therefore","for example","in addition","moreover")):
            sentence_tips.append(f\"Sentence {i+1} is long ({len(words)} words). Consider splitting it and adding clear transitions.\")

    return {
        "feedback": feedback,
        "marker_explanations": marker_explanations,
        "markers_found": markers_found,
        "sentences": sentences,
        "word_count": word_count,
        "paras": paras,
        "sentence_tips": sentence_tips
    }

# ------------------------------
# UI
# ------------------------------
st.markdown("<h1 style='text-align:center'>Discourse Marker Doctor ✨</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center'>Analyze, learn, edit and save — tailored feedback on transitions for essays.</p>", unsafe_allow_html=True)
st.write("---")

with st.sidebar:
    st.header("Controls")
    essay_type = st.selectbox("Essay type", ["Argumentative", "Narrative", "Descriptive", "Expository"], index=0)
    load_example = st.checkbox("Load example essay")
    autosave = st.checkbox("Autosave analysis to session", value=True)
    export_format = st.radio("Export format", ["TXT", "JSON"], index=0)
    st.markdown("**UI options**")
    show_highlight = st.checkbox("Highlight markers in essay", value=True)
    st.markdown("---")
    st.markdown("Teacher tools")
    save_history = st.checkbox("Keep session history (for teacher review)", value=False)
    st.markdown("Tip: Use the 'Download' buttons in the analysis area to save essays and feedback.")

if load_example:
    example = ("First, education is important. For example, it helps people get jobs. "
               "However, not everyone has access to quality schools. Therefore, governments must invest more. "
               "In conclusion, action is needed.")
else:
    example = ""

essay = st.text_area("Paste or type your essay here:", value=example, height=320, key="essay")

col1, col2 = st.columns([3,1])

with col2:
    st.write("### Actions")
    if st.button("Analyze ✨"):
        result = give_feedback(essay, essay_type)
        st.session_state['last_result'] = result
        st.session_state['last_essay'] = essay
        if autosave:
            st.session_state['autosave_time'] = datetime.utcnow().isoformat()
            st.success("Analysis autosaved in session.")
    if st.button("Reset"):
        st.session_state.pop('last_result', None)
        st.session_state.pop('last_essay', None)
        st.experimental_rerun()
    if st.button("Save to file"):
        # save current essay text to downloadable file
        if essay.strip():
            filename = f"essay_saved_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.txt"
            st.download_button("Download saved essay", essay, file_name=filename)
            st.success(f"Saved as {filename}")
        else:
            st.error("No essay to save.")

# show analysis if available
if 'last_result' in st.session_state:
    res = st.session_state['last_result']
    st.success("Analysis complete ✅")
    # top metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("Words", res["word_count"])
    m2.metric("Unique marker types", len(res["markers_found"]))
    m3.metric("Total marker uses", sum(v["count"] for v in res["markers_found"].values()))

    st.markdown("### Marker Frequency")
    marker_names = list(res["markers_found"].keys())
    marker_counts = [res["markers_found"][m]["count"] for m in marker_names]
    if marker_names:
        fig, ax = plt.subplots(figsize=(6,2))
        ax.bar(marker_names, marker_counts)
        ax.set_ylabel("Count")
        ax.set_xticklabels(marker_names, rotation=45, ha='right')
        st.pyplot(fig)

    st.markdown("### Highlighted Essay")
    if show_highlight:
        highlighted = highlight_text(st.session_state.get('last_essay', essay), res["markers_found"])
        st.markdown(highlighted, unsafe_allow_html=True)
    else:
        st.text_area("Essay (no highlighting)", st.session_state.get('last_essay', essay), height=200)

    st.markdown("### Detailed Marker Report")
    for m, info in res["markers_found"].items():
        st.markdown(f"**{m}** — {info['info']['type'].capitalize()} — used {info['count']} time(s)")
        st.write(f"_Function_: {info['info']['function']}")
        for occ in info["occurrences"]:
            sent = occ.get("sentence", "")
            if sent:
                # highlight marker within the sentence
                sent_html = html.escape(sent)
                sent_html = re.sub(re.escape(m), f"<b>{m}</b>", sent_html, flags=re.IGNORECASE)
                st.markdown(f"> {sent_html}", unsafe_allow_html=True)

    st.markdown("### Feedback & Suggestions")
    for f in res["feedback"]:
        st.write("- " + f)
    if res["sentence_tips"]:
        st.markdown("#### Sentence-level tips")
        for s in res["sentence_tips"]:
            st.write("- " + s)
    if res["paras"]:
        st.markdown("#### Paragraph notes")
        st.write(f"Detected {len(res['paras'])} paragraphs (split by blank lines).")

    # editing area
    st.markdown("---")
    st.markdown("### Edit & Save")
    edited = st.text_area("Edit the essay here (make changes then Save)", value=st.session_state.get('last_essay', essay), height=200, key="edit_area")
    if st.button("Save edited essay 💾"):
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        filename = f"edited_essay_{timestamp}.txt"
        st.download_button("Download edited essay", edited, file_name=filename)
        st.success(f"Saved as {filename}")

    # export feedback
    st.markdown("---")
    st.markdown("### Export Analysis")
    export_payload = {
        "essay": st.session_state.get('last_essay', essay),
        "analysis": res,
        "generated_at": datetime.utcnow().isoformat()
    }
    if export_format == "TXT":
        export_text = f"Essay:\\n\\n{export_payload['essay']}\\n\\n---\\n\\nAnalysis:\\n\\n" + json.dumps(export_payload["analysis"], indent=2)
        st.download_button("Download TXT", export_text, file_name=f"essay_feedback_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.txt")
    else:
        st.download_button("Download JSON", json.dumps(export_payload, indent=2), file_name=f"essay_feedback_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.json")

    with st.expander("Fun tips & mini-challenges 🎯"):
        st.markdown("- Replace a frequently used marker with a synonym (mini challenge!).")
        st.markdown("- Try to use at least one marker from each category (addition, contrast, result).")
        st.balloons()

    # optional teacher history save
    if save_history:
        history = st.session_state.get("history", [])
        history.append({"timestamp": datetime.utcnow().isoformat(), "essay": st.session_state.get('last_essay', essay), "analysis": res})
        st.session_state["history"] = history
        st.success("Analysis added to session history (visible to teacher in this session).")

else:
    st.info("No analysis yet. Paste an essay and click Analyze ✨ to begin.")

st.markdown("---")
st.markdown("Made with ❤️ — Discourse Marker Doctor. Deploy on Streamlit Cloud by adding this file to your GitHub repo with a requirements.txt containing `streamlit` and `matplotlib`.")
