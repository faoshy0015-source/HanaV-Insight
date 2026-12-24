"""Shared production KIS authentication for the radar and gold pages."""
import os
import streamlit as st
from futures_radar_engine import token

def setting(name):
    try:
        val=st.secrets.get(name,"")
        if isinstance(val,str) and val.strip(): return val.strip()
    except Exception: pass
    return os.getenv(name,"").strip()

@st.cache_data(ttl=72000,show_spinner=False)
def access_token(key,secret):
    return token(key,secret)

