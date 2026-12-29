"""Construct synthetic inputs and expectations without importing either parser."""
from datetime import date, timedelta
from random import Random
from string import ascii_letters, digits

SEEDS = (42, 1984, 65537, 20261230)
PER_SEED = 256
SIZES = (1023, 1024, 1025, 4096, 16384, 65536, 1048576)
FIELDS = {
    "AUTH": ("source_ip", "user", "event_action"),
    "PROXY": ("event_time", "source_ip", "decision", "bytes_out"),
    "DNS": ("query_name", "response_code", "client_ip"),
}
SUFFIXES = ("\n", "\r\n", "\0", "\t", " ", "\u2028", " extra=1", "|tail")


def render(kind, values):
    if kind == "AUTH":
        return "AUTH src={} user={} action={}".format(*values)
    if kind == "PROXY":
        return "PROXY|" + "|".join(values)
    if kind == "DNS":
        return "DNS q={} rcode={} client={}".format(*values)
    raise ValueError(kind)


def family(kind, rng, index):
    """A valid event, a related valid event, then a shape-preserving invalid value."""
    ident = f"x{index:03x}"
    ip = rng.choice(("192.0.2.", "198.51.100.", "203.0.113.")) + str(rng.randrange(256))
    if kind == "AUTH":
        user = ident + "".join(rng.choices(ascii_letters + digits + "_.@-", k=rng.randrange(61)))
        action, other = rng.sample(("ALLOW", "DENY"), 2)
        bad = (f"{rng.randint(256,999)}.0.2.1", f"192.0.2.0{rng.randrange(10)}")
        return ([ip, user, action], [ip, user, other], [bad[index % 2], user, action],
                "flip_action", ("octet_range", "padded_octet")[index % 2])
    if kind == "DNS":
        label = ident + "".join(rng.choices(ascii_letters + digits, k=rng.randrange(60)))
        host = label + ".Example"
        code = rng.choice(("NOERROR", "NXDOMAIN"))
        bad = ("-" + host, label + "-.example", label + "..example",
               label.ljust(64, "a") + ".example", host + ".")
        i = index % len(bad)
        return ([host, code, ip], [host.swapcase(), code, ip], [bad[i], code, ip],
                "case_invariance", ("leading_dash", "trailing_dash", "empty_label",
                                    "long_label", "trailing_dot")[i])
    if kind != "PROXY":
        raise ValueError(kind)
    day = date(1990, 1, 1) + timedelta(days=rng.randrange(36525))
    # Pair the minute and second with the row index to keep events distinct.
    clock = f"{index // 60:02d}:{index % 60:02d}Z"
    stamp = f"{day.isoformat()}T{rng.randrange(24):02d}:{clock}"
    decision = rng.choice(("BLOCK", "PERMIT"))
    n = rng.choice((0, 1, 2147483647, rng.randrange(2147483648)))
    raw = [stamp, ip, decision, str(n)]
    bad = raw.copy()
    i = index % 5
    if i == 0:
        bad[0] = f"{day.year}-02-30T00:{clock}"
    elif i == 1:
        bad[0] = f"{day.isoformat()}T24:{clock}"
    elif i == 2:
        bad[3] = str(rng.randint(2147483648, 9999999999))
    elif i == 3:
        bad[3] = "0" + str(rng.randrange(1000000000))
    else:
        bad[1] = "192.0.2.256"
    return (raw, raw[:3] + [str(2147483647-n)], bad, "complement_uint",
            ("calendar", "hour", "uint_range", "padded_uint", "octet_range")[i])


def expected(kind, raw):
    parsed = dict(zip(FIELDS[kind], raw, strict=True))
    if kind == "PROXY":
        parsed["bytes_out"] = int(raw[3])
    elif kind == "DNS":
        parsed["query_name"] = raw[0].lower()
    return parsed


def rows(kind):
    for block, seed in enumerate(SEEDS):
        rng = Random(seed)
        for i in range(PER_SEED):
            index = block * PER_SEED + i
            key = f"{kind}-{seed}-{i:03d}"
            raw, changed, bad, prop, reason = family(kind, rng, index)
            for tag, values, why in (("base", raw, "valid"), ("related", changed, prop),
                                     ("semantic", bad, reason)):
                valid = tag != "semantic"
                yield dict(id=key+"-"+tag, subset="generated", reason=why, groups=values,
                           outcome="accept" if valid else "reject_semantic",
                           parsed=expected(kind, values) if valid else None), render(kind, values)
            suffix = SUFFIXES[i % len(SUFFIXES)]
            yield dict(id=key+"-suffix", subset="generated", reason="suffix_"+str(i % 8),
                       groups=None, parsed=None, outcome="reject_lexical"), render(kind, raw)+suffix
    prefixes = {"AUTH": "AUTH src=192.0.2.1 user=",
                "DNS": "DNS q=",
                "PROXY": "PROXY|2026-12-29T10:00:00Z|192.0.2.1|BLOCK|"}
    prefix = prefixes[kind]
    for size in SIZES:
        line = prefix + ("7" if kind == "PROXY" else "a") * (size-len(prefix))
        yield dict(id=f"{kind}-length-{size}", subset="length", reason="oversized_token",
                   groups=None, parsed=None, outcome="reject_lexical"), line
