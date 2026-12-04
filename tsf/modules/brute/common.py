def read_lines(path):
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            value = line.rstrip("\r\n")
            if value and not value.startswith("#"):
                yield value


def load_users(username, userlist):
    if userlist:
        return list(read_lines(userlist))
    if username:
        return [username]
    raise ValueError("set USERNAME or USERLIST")
