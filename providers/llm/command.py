from providers.adapter import invoke


def screenplay(cfg, story, draft, path):
    invoke(cfg, "screenplay", {"story": story, "local_draft": draft}, path)
