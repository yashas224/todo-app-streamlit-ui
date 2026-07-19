import streamlit as st
import requests
from typing import Any, Dict, List

# ----------------------------
# Config
# ----------------------------
st.set_page_config(page_title="Todo Dashboard", page_icon="✅", layout="wide")
API_BASE = "http://127.0.0.1:8000"  # change to your Render URL when deployed

# ----------------------------
# Session state
# ----------------------------
if "token" not in st.session_state:
    st.session_state.token = ""
if "username" not in st.session_state:
    st.session_state.username = ""


# ----------------------------
# Helpers
# ----------------------------
def api_url(path: str) -> str:
    return f"{API_BASE}{path}"


def safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"detail": resp.text}


def auth_headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {st.session_state.token}",
        "Content-Type": "application/json",
    }


def logout() -> None:
    st.session_state.token = ""
    st.session_state.username = ""


def todo_status_icon(complete: bool) -> str:
    # complete=True -> green tick
    return "✅" if complete else "⏳"


def todo_owner_label(todo: Dict[str, Any]) -> str:
    owner = todo.get("username") or todo.get("owner_username") or todo.get("user_name")
    if owner and owner == st.session_state.username:
        return "Me"
    return owner or "Me"


# ----------------------------
# API wrappers
# ----------------------------
def signup_user(username: str, email: str, first_name: str, last_name: str, password: str, role: str = "user"):
    payload = {
        "username": username,
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "password": password,
        "role": role,
    }
    return requests.post(api_url("/auth/"), json=payload, timeout=20)


def login_user(username: str, password: str):
    return requests.post(
        api_url("/auth/token"),
        data={"username": username, "password": password},
        timeout=20,
    )


def get_me():
    return requests.get(api_url("/user/"), headers=auth_headers(), timeout=20)


def change_password(new_password: str):
    return requests.put(
        api_url("/user/update/password"),
        json={"password": new_password},
        headers=auth_headers(),
        timeout=20,
    )


def get_todos():
    return requests.get(api_url("/todos"), headers=auth_headers(), timeout=20)


def add_todo(title: str, description: str, priority: int):
    payload = {
        "title": title,
        "description": description,
        "priority": priority,
        "complete": False,
    }
    return requests.post(api_url("/todos"), json=payload, headers=auth_headers(), timeout=20)


def update_todo(todo_id: int, title: str, description: str, priority: int, complete: bool):
    payload = {
        "title": title,
        "description": description,
        "priority": priority,
        "complete": complete,
    }
    return requests.put(api_url(f"/todos/{todo_id}"), json=payload, headers=auth_headers(), timeout=20)


def delete_todo(todo_id: int):
    return requests.delete(api_url(f"/todos/{todo_id}"), headers=auth_headers(), timeout=20)


def toggle_complete(todo: Dict[str, Any]):
    return update_todo(
        todo_id=todo["id"],
        title=todo["title"],
        description=todo["description"],
        priority=todo["priority"],
        complete=not todo["complete"],
    )


# ----------------------------
# Sidebar
# ----------------------------
with st.sidebar:
    if st.session_state.token:
        st.success(f"Logged in as: **{st.session_state.username}**")
        if st.button("Logout"):
            logout()
            st.rerun()

st.title("Todo Service Demo")

# ----------------------------
# Login / Signup
# ----------------------------
if not st.session_state.token:
    st.subheader("Welcome")
    tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

    with tab_login:
        with st.form("login_form"):
            l_user = st.text_input("Username")
            l_pass = st.text_input("Password", type="password")
            l_submit = st.form_submit_button("Login")

        if l_submit:
            if not l_user or not l_pass:
                st.warning("Enter username and password.")
            else:
                try:
                    resp = login_user(l_user, l_pass)
                    body = safe_json(resp)
                    if resp.status_code == 200 and "access_token" in body:
                        st.session_state.token = body["access_token"]
                        st.session_state.username = l_user
                        st.success("Login successful.")
                        st.rerun()
                    else:
                        st.error(f"Login failed: {body.get('detail', body)}")
                except Exception as e:
                    st.error(f"Login error: {e}")

    with tab_signup:
        with st.form("signup_form"):
            s_user = st.text_input("Username", key="su_user")
            s_email = st.text_input("Email", key="su_email")
            s_first = st.text_input("First Name", key="su_first")
            s_last = st.text_input("Last Name", key="su_last")
            s_pass = st.text_input("Password", type="password", key="su_pass")
            s_submit = st.form_submit_button("Create Account")

        if s_submit:
            if not all([s_user, s_email, s_first, s_last, s_pass]):
                st.warning("Fill all signup fields.")
            else:
                try:
                    resp = signup_user(s_user, s_email, s_first, s_last, s_pass)
                    body = safe_json(resp)
                    if resp.status_code in (200, 201):
                        st.success("Signup successful. Please login.")
                    else:
                        st.error(f"Signup failed: {body.get('detail', body)}")
                except Exception as e:
                    st.error(f"Signup error: {e}")

    st.stop()

# ----------------------------
# Account panel
# ----------------------------
st.subheader("Account")
c1, c2 = st.columns(2)

with c1:
    if st.button("Get My Details"):
        try:
            resp = get_me()
            body = safe_json(resp)
            if resp.status_code == 200:
                st.json(body)
            else:
                st.error(f"Failed: {body.get('detail', body)}")
        except Exception as e:
            st.error(f"Error: {e}")

with c2:
    with st.expander("Change Password"):
        with st.form("change_password_form"):
            new_pw = st.text_input("New Password", type="password")
            cp_submit = st.form_submit_button("Update Password")
        if cp_submit:
            if not new_pw:
                st.warning("Enter new password.")
            else:
                try:
                    resp = change_password(new_pw)
                    if resp.status_code in (200, 204):
                        st.success("Password updated.")
                    else:
                        st.error(f"Failed: {safe_json(resp).get('detail', '')}")
                except Exception as e:
                    st.error(f"Error: {e}")

st.divider()

# ----------------------------
# Load todos
# ----------------------------
todos: List[Dict[str, Any]] = []
try:
    resp = get_todos()
    body = safe_json(resp)
    if resp.status_code == 200 and isinstance(body, list):
        todos = body
    else:
        st.warning(f"Could not load todos: {body.get('detail', body)}")
except Exception as e:
    st.warning(f"Todo fetch error: {e}")

# ----------------------------
# Todo board
# ----------------------------
st.subheader("Todos by Priority")
cols = st.columns(5)

for priority in range(1, 6):
    with cols[priority - 1]:
        st.markdown(f"### Priority {priority}")

        with st.form(f"add_todo_p{priority}"):
            t_title = st.text_input("Title", key=f"title_{priority}")
            t_desc = st.text_area("Description", key=f"desc_{priority}")
            add_submit = st.form_submit_button("Add Todo")

        if add_submit:
            if not t_title or len(t_title) < 3:
                st.warning("Title must be at least 3 chars.")
            elif not t_desc or len(t_desc) < 3:
                st.warning("Description must be at least 3 chars.")
            else:
                try:
                    resp = add_todo(t_title, t_desc, priority)
                    body = safe_json(resp)
                    if resp.status_code in (200, 201):
                        st.success("Todo added.")
                        st.rerun()
                    else:
                        st.error(f"Add failed: {body.get('detail', body)}")
                except Exception as e:
                    st.error(f"Error: {e}")

        priority_todos = [t for t in todos if t.get("priority") == priority]
        if not priority_todos:
            st.caption("No todos")
        else:
            for todo in priority_todos:
                todo_id = todo.get("id")
                complete = bool(todo.get("complete", False))
                title = todo.get("title", "Untitled")
                desc = todo.get("description", "")
                owner = todo_owner_label(todo)
                icon = todo_status_icon(complete)

                st.markdown(f"{icon} **{title}**")
                st.write(desc)
                st.caption(f"Owner: {owner}")

                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("Toggle", key=f"toggle_{todo_id}"):
                        try:
                            resp = toggle_complete(todo)
                            if resp.status_code in (200, 204):
                                st.rerun()
                            else:
                                st.error(f"Toggle failed: {safe_json(resp).get('detail', '')}")
                        except Exception as e:
                            st.error(f"Error: {e}")

                with b2:
                    if st.button("Edit", key=f"edit_btn_{todo_id}"):
                        st.session_state[f"editing_{todo_id}"] = True

                with b3:
                    if st.button("Delete", key=f"delete_{todo_id}"):
                        try:
                            resp = delete_todo(todo_id)
                            if resp.status_code in (200, 204):
                                st.rerun()
                            else:
                                st.error(f"Delete failed: {safe_json(resp).get('detail', '')}")
                        except Exception as e:
                            st.error(f"Error: {e}")

                if st.session_state.get(f"editing_{todo_id}", False):
                    with st.form(f"edit_form_{todo_id}"):
                        e_title = st.text_input("Edit Title", value=title, key=f"etitle_{todo_id}")
                        e_desc = st.text_area("Edit Description", value=desc, key=f"edesc_{todo_id}")
                        e_priority = st.selectbox(
                            "Edit Priority",
                            options=[1, 2, 3, 4, 5],
                            index=max(0, min(4, int(todo.get("priority", 1)) - 1)),
                            key=f"epriority_{todo_id}",
                        )
                        e_complete = st.checkbox("Completed", value=complete, key=f"ecomplete_{todo_id}")

                        s1, s2 = st.columns(2)
                        with s1:
                            save = st.form_submit_button("Save")
                        with s2:
                            cancel = st.form_submit_button("Cancel")

                    if save:
                        if not e_title or len(e_title) < 3:
                            st.warning("Title must be at least 3 chars.")
                        elif not e_desc or len(e_desc) < 3:
                            st.warning("Description must be at least 3 chars.")
                        else:
                            try:
                                resp = update_todo(todo_id, e_title, e_desc, e_priority, e_complete)
                                if resp.status_code in (200, 204):
                                    st.session_state[f"editing_{todo_id}"] = False
                                    st.success("Todo updated.")
                                    st.rerun()
                                else:
                                    st.error(f"Update failed: {safe_json(resp).get('detail', '')}")
                            except Exception as e:
                                st.error(f"Error: {e}")

                    if cancel:
                        st.session_state[f"editing_{todo_id}"] = False
                        st.rerun()

                st.divider()