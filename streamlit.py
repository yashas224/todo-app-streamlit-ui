import os
from typing import Any, Dict, List

import requests
import streamlit as st

# ----------------------------
# Config
# ----------------------------
st.set_page_config(page_title="Todo Dashboard", page_icon="✅", layout="wide")
API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")


# ----------------------------
# Session state
# ----------------------------
if "token" not in st.session_state:
    st.session_state.token = ""
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = ""


# ----------------------------
# Helpers
# ----------------------------
def api_url(path: str) -> str:
    return f"{API_BASE.rstrip('/')}{path}"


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
    st.session_state.role = ""


def todo_status_icon(complete: bool) -> str:
    return "✅" if complete else "⏳"


def my_owner_label(todo: Dict[str, Any]) -> str:
    # For user panel only
    owner = todo.get("username")
    if owner and owner == st.session_state.username:
        return "Me"
    return owner or "Me"


# ----------------------------
# API wrappers
# ----------------------------
def signup_user(
    username: str,
    email: str,
    first_name: str,
    last_name: str,
    password: str,
    role: str,
):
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


def change_password(current_password: str, new_password: str):
    return requests.put(
        api_url("/user/update/password"),
        json={"currentPassword": current_password, "newPassword": new_password},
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


def admin_get_all_todos():
    return requests.get(api_url("/admin/todos"), headers=auth_headers(), timeout=20)


def admin_delete_todo(todo_id: int):
    return requests.delete(api_url(f"/admin/todos/{todo_id}"), headers=auth_headers(), timeout=20)


# ----------------------------
# Sidebar
# ----------------------------
with st.sidebar:
    if st.session_state.token:
        st.success(f"Logged in as: **{st.session_state.username}**")
        if st.session_state.role:
            st.caption(f"Role: `{st.session_state.role}`")
        if st.button("Logout"):
            logout()
            st.rerun()

st.title("Todo Application")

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

                        # fetch role from /user
                        me_resp = get_me()
                        me_body = safe_json(me_resp)
                        if me_resp.status_code == 200 and isinstance(me_body, dict):
                            st.session_state.role = me_body.get("role", "")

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
            s_role = st.selectbox("Role", options=["user", "admin"], index=0, key="su_role")
            s_submit = st.form_submit_button("Create Account")

        if s_submit:
            if not all([s_user, s_email, s_first, s_last, s_pass, s_role]):
                st.warning("Fill all signup fields.")
            else:
                try:
                    resp = signup_user(s_user, s_email, s_first, s_last, s_pass, s_role)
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
                st.session_state.role = body.get("role", st.session_state.role)
                st.json(body)
            else:
                st.error(f"Failed: {body.get('detail', body)}")
        except Exception as e:
            st.error(f"Error: {e}")

with c2:
    with st.expander("Change Password"):
        with st.form("change_password_form"):
            current_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password")
            cp_submit = st.form_submit_button("Update Password")

        if cp_submit:
            if not current_pw or not new_pw:
                st.warning("Enter current and new password.")
            else:
                try:
                    resp = change_password(current_pw, new_pw)
                    if resp.status_code in (200, 204):
                        st.success("Password updated. Logging out...")
                        logout()
                        st.rerun()
                    else:
                        st.error(f"Failed: {safe_json(resp).get('detail', '')}")
                except Exception as e:
                    st.error(f"Error: {e}")

st.divider()

# ----------------------------
# My Todos by Priority
# ----------------------------
st.subheader("My Todos by Priority")

my_todos: List[Dict[str, Any]] = []
try:
    resp = get_todos()
    body = safe_json(resp)
    if resp.status_code == 200 and isinstance(body, list):
        my_todos = body
    else:
        st.warning(f"Could not load your todos: {body.get('detail', body)}")
except Exception as e:
    st.warning(f"Todo fetch error: {e}")

my_cols = st.columns(5)

for priority in range(1, 6):
    with my_cols[priority - 1]:
        st.markdown(f"### Priority {priority}")

        with st.form(f"add_todo_p{priority}", clear_on_submit=True):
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
                    add_resp = add_todo(t_title, t_desc, priority)
                    add_body = safe_json(add_resp)
                    if add_resp.status_code in (200, 201):
                        st.success("Todo added.")
                        st.rerun()
                    else:
                        st.error(f"Add failed: {add_body.get('detail', add_body)}")
                except Exception as e:
                    st.error(f"Error: {e}")

        priority_todos = [t for t in my_todos if t.get("priority") == priority]
        if not priority_todos:
            st.caption("No todos")
        else:
            for todo in priority_todos:
                todo_id = todo.get("id")
                complete = bool(todo.get("complete", False))
                title = todo.get("title", "Untitled")
                desc = todo.get("description", "")
                icon = todo_status_icon(complete)

                st.markdown(f"{icon} **{title}**")
                st.write(desc)
                st.caption(f"Owner: {my_owner_label(todo)}")

                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("Toggle", key=f"toggle_{todo_id}"):
                        try:
                            tr = toggle_complete(todo)
                            if tr.status_code in (200, 204):
                                st.rerun()
                            else:
                                st.error(f"Toggle failed: {safe_json(tr).get('detail', '')}")
                        except Exception as e:
                            st.error(f"Error: {e}")

                with b2:
                    if st.button("Edit", key=f"edit_btn_{todo_id}"):
                        st.session_state[f"editing_{todo_id}"] = True

                with b3:
                    if st.button("Delete", key=f"delete_{todo_id}"):
                        try:
                            dr = delete_todo(todo_id)
                            if dr.status_code in (200, 204):
                                st.rerun()
                            else:
                                st.error(f"Delete failed: {safe_json(dr).get('detail', '')}")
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
                                ur = update_todo(todo_id, e_title, e_desc, e_priority, e_complete)
                                if ur.status_code in (200, 204):
                                    st.session_state[f"editing_{todo_id}"] = False
                                    st.success("Todo updated.")
                                    st.rerun()
                                else:
                                    st.error(f"Update failed: {safe_json(ur).get('detail', '')}")
                            except Exception as e:
                                st.error(f"Error: {e}")

                    if cancel:
                        st.session_state[f"editing_{todo_id}"] = False
                        st.rerun()

                st.divider()

# ----------------------------
# Admin Panel by Priority (Delete only)
# ----------------------------
if st.session_state.role == "admin":
    st.divider()
    st.subheader("Admin Panel (All Users Todos)")
    st.caption("Admin can view all todos and delete them. Update is disabled.")

    admin_todos: List[Dict[str, Any]] = []
    try:
        a_resp = admin_get_all_todos()
        a_body = safe_json(a_resp)
        if a_resp.status_code == 200 and isinstance(a_body, list):
            admin_todos = a_body
        else:
            st.warning(f"Could not load admin todos: {a_body.get('detail', a_body)}")
    except Exception as e:
        st.warning(f"Admin todo fetch error: {e}")

    admin_cols = st.columns(5)

    for priority in range(1, 6):
        with admin_cols[priority - 1]:
            st.markdown(f"### Priority {priority}")

            p_todos = [t for t in admin_todos if t.get("priority") == priority]
            if not p_todos:
                st.caption("No todos")
            else:
                for todo in p_todos:
                    tid = todo.get("id")
                    title = todo.get("title", "Untitled")
                    desc = todo.get("description", "")
                    complete = bool(todo.get("complete", False))
                    icon = todo_status_icon(complete)
                    user_id = todo.get("user_id", "NA")

                    st.markdown(f"{icon} **{title}**")
                    st.write(desc)
                    st.caption(f"User ID: {user_id}")

                    if st.button("Delete", key=f"admin_delete_{tid}"):
                        try:
                            d_resp = admin_delete_todo(tid)
                            if d_resp.status_code in (200, 204):
                                st.success("Todo deleted.")
                                st.rerun()
                            else:
                                st.error(f"Delete failed: {safe_json(d_resp).get('detail', '')}")
                        except Exception as e:
                            st.error(f"Error: {e}")

                    st.divider()