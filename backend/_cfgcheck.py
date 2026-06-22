import sys
print("PY START", flush=True)
sys.path.insert(0, r"D:\workspace\requirement-ocean\backend")
try:
    from app.config import settings
    print("imported ok", flush=True)
    print("provider :", settings.llm_provider)
    print("model    :", settings.llm_model)
    print("base_url :", settings.base_url)
    print("anth_url :", settings.llm_anthropic_base_url)
    print("configured:", settings.is_configured())
    k = settings.llm_api_key
    print("key      :", (k[:7] + "..." + k[-4:]) if k else "(empty)")
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(2)
