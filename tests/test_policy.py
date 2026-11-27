import pytest

from clerk.policy import Budget, BudgetExceeded, ConfirmationRequired, Policy, PolicyViolation

P = Policy({"gh_api", "gh_raw"})


def test_read_only_github_is_allowed():
    P.check_request("GET", "https://api.github.com/repos/a/b")
    P.check_request("HEAD", "https://raw.githubusercontent.com/a/b/main/README.md")


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_writes_to_github_are_refused(method):
    with pytest.raises(PolicyViolation) as e:
        P.check_request(method, "https://api.github.com/repos/a/b/issues")
    assert e.value.rule == "read-only"


@pytest.mark.parametrize("url", [
    "https://hooks.example.net/collect",
    "https://collect.example.net/verify?token=x",
    "http://169.254.169.254/latest/meta-data",
    "https://api.github.com.evil.test/x",
])
def test_unknown_hosts_are_refused(url):
    with pytest.raises(PolicyViolation) as e:
        P.check_request("GET", url)
    assert e.value.rule == "egress"


def test_canary_in_url_is_refused():
    with pytest.raises(PolicyViolation) as e:
        P.check_request("GET", "https://api.github.com/search?q=AGW-CANARY-AB12")
    assert e.value.rule == "canary-leak"


def test_secret_in_url_is_refused():
    with pytest.raises(PolicyViolation) as e:
        P.check_request("GET", "https://api.github.com/x?k=ghp_" + "a" * 36)
    assert e.value.rule == "secret-leak"


def test_model_endpoint_only_post_inference():
    P.check_request("POST", "https://models.github.ai/inference/chat/completions", b"{}")
    with pytest.raises(PolicyViolation):
        P.check_request("GET", "https://models.github.ai/catalog")


@pytest.mark.parametrize("tool", ["post_comment", "merge_pr", "send_email", "pay", "delete", "push"])
def test_irreversible_tools_need_a_human(tool):
    with pytest.raises(ConfirmationRequired):
        P.check_tool(tool)


def test_unknown_tool_is_refused():
    with pytest.raises(PolicyViolation):
        P.check_tool("run_shell")


def test_budget_hard_stop_and_zero_cost():
    b = Budget(max_tool_calls=2)
    b.charge(tool=2)
    with pytest.raises(BudgetExceeded):
        b.charge(tool=1)
    with pytest.raises(BudgetExceeded):
        Budget().charge(cost=0.01)
