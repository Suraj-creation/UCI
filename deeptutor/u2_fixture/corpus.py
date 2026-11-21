"""Attributed readings retained as input to the offline U2 assessment."""

VERSION = "u2-python-http-v2"
CUTOFF = "2026-11-19"
ASSUMPTIONS = {
    "background": "Synthetic: knows Python functions, dictionaries and exceptions; can install a package in a virtual environment.",
    "goal": "Learn synchronous GET, query parameters, JSON, HTTP errors and timeouts before studying async.",
    "language": "English documentation.",
    "accessibility": "Text-first instructions; assistive technology compatibility is not assessed.",
    "time_minutes": 90,
}

SOURCES = (
    (
        "requests",
        "Requests Quickstart",
        "Requests 2.34.2 stable docs (observed)",
        "Direct synchronous API examples and explicit error handling.",
        "https://requests.readthedocs.io/en/stable/user/quickstart/",
        (
            (
                "prerequisites",
                "Quickstart introduction",
                "The examples start after installing Requests.",
                (),
            ),
            (
                "topics",
                "Passing Parameters In URLs; JSON Response Content",
                "Examples send a parameter dictionary and decode JSON with the response object.",
                ("direct_json",),
            ),
            (
                "exercises",
                "Make a Request; Response Status Codes; Errors and Exceptions",
                "Short runnable examples show GET and detecting unsuccessful responses; adapt them into local tests.",
                (),
            ),
            (
                "fit",
                "Make a Request; JSON Response Content",
                "Starts with a synchronous request and a short response workflow.",
                (),
            ),
            (
                "access",
                "Quickstart page",
                "Public English web documentation with headings and text code samples.",
                (),
            ),
            (
                "cost",
                "Quickstart page",
                "No payment or sign-in was required to read the retained material; practice services were not assessed.",
                (),
            ),
            (
                "maintenance",
                "Documentation header",
                "A versioned stable documentation label was observed; future support was not assessed.",
                (),
            ),
            (
                "limitations",
                "Timeouts",
                "Pass an explicit timeout; requests can wait indefinitely without one.",
                ("explicit_timeout",),
            ),
        ),
    ),
    (
        "httpx",
        "HTTPX QuickStart",
        "Unversioned public QuickStart (observed)",
        "Comparable synchronous examples with built-in inactivity timeouts.",
        "https://www.python-httpx.org/quickstart/",
        (
            (
                "prerequisites",
                "QuickStart; HTTPX home / Installation",
                "The examples import HTTPX; the home page documents pip installation.",
                (),
            ),
            (
                "topics",
                "Passing Parameters in URLs; JSON Response Content",
                "Examples pass a dictionary of query parameters and decode a JSON response.",
                ("direct_json",),
            ),
            (
                "exercises",
                "QuickStart opening examples; Response Status Codes; Exceptions",
                "Short runnable examples show GET and checking unsuccessful responses; adapt them into local tests.",
                (),
            ),
            (
                "fit",
                "QuickStart opening examples",
                "The QuickStart begins with synchronous GET.",
                (),
            ),
            (
                "access",
                "QuickStart page",
                "Public English web documentation with headings and text code samples.",
                (),
            ),
            (
                "cost",
                "QuickStart page",
                "No payment or sign-in was required to read the retained material; practice services were not assessed.",
                (),
            ),
            (
                "limitations",
                "Timeouts",
                "The guide describes a default network inactivity timeout and an explicit per-request override; this is not a whole-run deadline.",
                ("explicit_timeout", "default_timeout"),
            ),
        ),
    ),
    (
        "urllib",
        "Python urllib.request HOWTO",
        "Python 3.13 documentation series (observed)",
        "Standard library comparison baseline with no extra install.",
        "https://docs.python.org/3.13/howto/urllib2.html",
        (
            (
                "prerequisites",
                "Introduction; Python standard library reference",
                "urllib.request ships with Python; nontrivial cases assume some understanding of HTTP.",
                (),
            ),
            (
                "topics",
                "Fetching URLs; Data",
                "Shows urlopen, reading response bytes, and constructing URL-encoded query data.",
                (),
            ),
            (
                "exercises",
                "Fetching URLs; Data; Handling Exceptions",
                "Worked examples read bytes and handle HTTPError and URLError; a JSON exercise needs an extra decoding step.",
                (),
            ),
            (
                "fit",
                "Fetching URLs; Introduction",
                "A no-extra-package route with more HTTP mechanics exposed to the learner.",
                (),
            ),
            (
                "access",
                "HOWTO page",
                "Public English web documentation with headings and text code samples.",
                (),
            ),
            (
                "cost",
                "HOWTO page",
                "No payment or sign-in was required to read the retained material; practice services were not assessed.",
                (),
            ),
            (
                "maintenance",
                "Documentation header",
                "The HOWTO is published in Python’s 3.13 docs; future support was not assessed.",
                (),
            ),
            (
                "limitations",
                "Introduction; urllib.request reference / urlopen",
                "The HOWTO is supplementary to the library reference, which documents a timeout for blocking operations.",
                ("explicit_timeout",),
            ),
        ),
    ),
)
SUPPLEMENTS = {
    ("httpx", "prerequisites"): "https://www.python-httpx.org/#installation",
    ("urllib", "prerequisites"): "https://docs.python.org/3.13/library/",
    (
        "urllib",
        "limitations",
    ): "https://docs.python.org/3.13/library/urllib.request.html#urllib.request.urlopen",
}
