def choose_path(flag: bool, value: int) -> str:
    if flag and value > 10:
        return "high"
    elif flag and value <= 10:
        return "mid"
    else:
        return "low"