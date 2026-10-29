# Rollback
1. Cloudflare dashboard -> Workers & Pages -> tonboxai -> Deployments.
2. Pick the last good deployment -> "Rollback to this deployment".
3. Fix in a branch; `python3 tools/check_site.py`; push again.
Git alternative: `git revert <bad-commit>` and push.
