import streamlit as st
import pandas as pd
import json
import time
from database import *
from llm_service import configure_genai, get_gemini_response

st.set_page_config(layout="wide", page_title="Smart Mail Agent")
init_db()

if 'selected_email_id' not in st.session_state:
    st.session_state.selected_email_id = None
if 'page' not in st.session_state:
    st.session_state.page = "Inbox"
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'prompt_text_area' not in st.session_state:
    st.session_state.prompt_text_area = ""
if 'last_llm_result' not in st.session_state:
    st.session_state.last_llm_result = None
if 'llm_action_type' not in st.session_state:
    st.session_state.llm_action_type = None


with st.sidebar:
    st.title("📧 MailAgent")

    # api_key = st.text_input("Google GenAI API Key", type="password")
    # if api_key:
    #     configure_genai(api_key)
    #     st.success("Connected")
    api_key = "AIzaSyDa8ynsZgDWmE4jiaAl16K1qGJNIBp5qhw"
    configure_genai(api_key)
    st.markdown("---")
    if st.button("📥 Inbox", use_container_width=True):
        st.session_state.page = "Inbox"
        st.session_state.selected_email_id = None
        st.rerun()

    if st.button("📝 Drafts", use_container_width=True):
        st.session_state.page = "Drafts"
        st.session_state.selected_email_id = None
        st.rerun()

    if st.button("🚀 Sent", use_container_width=True):
        st.session_state.page = "Sent"
        st.session_state.selected_email_id = None
        st.rerun()

    if st.button("⚙️ Prompts", use_container_width=True):
        st.session_state.page = "Prompts"
        st.rerun()

    st.markdown("---")
    if st.button("🔄 Refresh / Load DB"):
        st.rerun()

col_mid, col_right = st.columns([3, 2])

with col_mid:
    st.header(st.session_state.page)
    if st.session_state.page == "Prompts":
        st.subheader("Manage Prompt Templates")
        prompts = get_prompts()
        for p in prompts:
            type_tag = " (Core)" if p['is_core'] else " (Custom)"
            with st.expander(f"{p['name']}{type_tag}"):
                st.write(f"**Default Text:** {p['user_text']}")

        st.markdown("### Add Custom Prompt")
        new_p_name = st.text_input("Prompt Name")
        new_p_text = st.text_area("Default Text")
        if st.button("Save New Prompt"):
            create_custom_prompt(new_p_name, new_p_text)
            st.success("Prompt Saved!")
            st.rerun()

    elif st.session_state.selected_email_id is None:
        status_map = {"Inbox": "inbox", "Sent": "sent", "Drafts": "draft"}
        emails = get_emails_by_status(status_map[st.session_state.page])

        if not emails:
            st.info(f"No emails in {st.session_state.page}")

        else:
            df = pd.DataFrame(emails)
            labels = df['label'].unique()

            for label in labels:
                st.subheader(f"📌 {label}")
                subset = df[df['label'] == label]

                for _, email in subset.iterrows():

                    col_a, col_b = st.columns([4, 1])
                    with col_a:
                        st.markdown(f"**{email['sender']}**")
                        st.caption(f"{email['subject']}")
                    with col_b:
                        if st.button("Open", key=f"open_{email['id']}"):
                            st.session_state.selected_email_id = email['id']
                            st.session_state.last_llm_result = None  # Reset chat on new email
                            st.session_state.llm_action_type = None
                            st.rerun()
                    st.markdown("---")

    else:
        email = get_email_by_id(st.session_state.selected_email_id)

        if st.button("⬅ Back to List"):
            st.session_state.selected_email_id = None
            st.rerun()

        st.markdown(f"## {email['subject']}")
        st.markdown(f"**From:** {email['sender']} | **To:** {email['receiver']}")
        st.markdown(f"**Date:** {email['timestamp']} | **Label:** `{email['label']}`")
        st.markdown("---")

        if st.session_state.page == "Drafts":
            new_body = st.text_area("Edit Draft Content", value=email['body'], height=300)

            c1, c2 = st.columns(2)
            with c1:
                if st.button("💾 Save Changes"):
                    update_draft_body(email['id'], new_body)
                    st.success("Draft Saved")
            with c2:
                if st.button("🚀 Send Email"):
                    send_draft(email['id'])
                    st.success("Email Sent!")
                    time.sleep(1)
                    st.session_state.selected_email_id = None
                    st.rerun()

        else:
            st.write(email['body'])

            if st.session_state.page == "Inbox":
                st.markdown("---")
                if st.button("Reply (Start Draft)"):
                    create_draft(email['sender'], "Re: " + email['subject'], "")
                    st.success("Draft created! Check Drafts tab.")

with col_right:
    st.markdown("### 🤖 AI Assistant")

    if st.session_state.selected_email_id:
        email = get_email_by_id(st.session_state.selected_email_id)
        prompts = get_prompts()
        cols = st.columns(len(prompts))

        selected_prompt = None
        for idx, p in enumerate(prompts):
            with cols[idx % 3]:
                if st.button(p['name'], key=f"btn_{p['name']}"):
                    st.session_state.prompt_text_area = p['user_text']
                    st.session_state.llm_action_type = p['name']

        user_instruction = st.text_area("Edit Instruction:", value=st.session_state.prompt_text_area)

        if st.button("✨ Run Agent"):
            if not api_key:
                st.error("Please enter API Key in sidebar")
            else:
                with st.spinner("Agent is thinking..."):
                    result = get_gemini_response(
                        st.session_state.llm_action_type,
                        user_instruction,
                        email['body']
                    )
                    st.session_state.last_llm_result = result

        if st.session_state.last_llm_result:
            st.markdown("#### Result")
            st.info(st.session_state.last_llm_result)

            if st.session_state.llm_action_type == "Reply":
                if st.button("💾 Save as Draft"):
                    # Extract body (simple cleanup)
                    draft_body = st.session_state.last_llm_result.replace("Subject:", "").strip()
                    create_draft(email['sender'], "Re: " + email['subject'], draft_body)
                    st.success("Saved to Drafts!")

            elif st.session_state.llm_action_type == "Categorize":
                new_lbl = st.session_state.last_llm_result.strip().replace(".", "")
                if st.button(f"🏷️ Apply Label: {new_lbl}"):
                    update_email_label(email['id'], new_lbl)
                    st.success(f"Label updated to {new_lbl}!")
                    time.sleep(1)
                    st.rerun()
            elif st.session_state.llm_action_type == "Summary":
                if st.button("📌 Pin Summary"):
                    save_summary_cache(email['id'], st.session_state.last_llm_result)
                    st.success("Summary pinned to email record.")

    else:
        st.markdown("*Select an email to chat.*")
        st.image("https://cdn-icons-png.flaticon.com/512/2665/2665448.png", width=100)  # Placeholder