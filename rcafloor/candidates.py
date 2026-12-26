"""Candidate components and reasons, copied from the RCA-agent prompts in
microsoft/OpenRCA (MIT): rca/baseline/rca_agent/prompt/basic_prompt_*.py.
These are shown to the agent, so a label-free baseline may use them."""


def _names(prefix, n):
    return [f"{prefix}_{i:03d}" for i in range(1, n + 1)]


_SERVICES = ["frontend", "shippingservice", "checkoutservice", "currencyservice", "adservice",
             "emailservice", "cartservice", "productcatalogservice", "recommendationservice",
             "paymentservice"]

_MARKET = (
    [f"node-{i}" for i in range(1, 7)]
    + [f"{s}{suffix}" for s in _SERVICES for suffix in ("-0", "-1", "-2", "2-0")]
    + _SERVICES,
    ["container CPU load", "container memory load", "container network packet retransmission",
     "container network packet corruption", "container network latency", "container packet loss",
     "container process termination", "container read I/O load", "container write I/O load",
     "node CPU load", "node CPU spike", "node memory consumption",
     "node disk read I/O consumption", "node disk write I/O consumption",
     "node disk space consumption"],
)

CANDIDATES = {
    "Bank": (
        ["apache01", "apache02", "Tomcat01", "Tomcat02", "Tomcat04", "Tomcat03", "MG01", "MG02",
         "IG01", "IG02", "Mysql01", "Mysql02", "Redis01", "Redis02"],
        ["high CPU usage", "high memory usage", "network latency", "network packet loss",
         "high disk I/O read usage", "high disk space usage", "high JVM CPU load",
         "JVM Out of Memory (OOM) Heap"],
    ),
    "Telecom": (
        _names("os", 22) + _names("docker", 8) + _names("db", 13),
        ["CPU fault", "network delay", "network loss", "db connection limit", "db close"],
    ),
    "Market-cloudbed-1": _MARKET,
    "Market-cloudbed-2": _MARKET,
}
