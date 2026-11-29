from .nodes import LoadAvatar, Speak

NODE_CLASS_MAPPINGS = {"TalkingheadLoadAvatar": LoadAvatar, "TalkingheadSpeak": Speak}
NODE_DISPLAY_NAME_MAPPINGS = {
    "TalkingheadLoadAvatar": "talkinghead Load Avatar",
    "TalkingheadSpeak": "talkinghead Speak",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
