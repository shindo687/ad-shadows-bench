# Orchestrator search contract v1

Every Task, Candidate, Reviewer, Examiner, workflow, and benchmark dispatch
must instantiate this small prompt block with resolved absolute paths:

```yaml
filesystem_search_contract:
  clone_destination: <absolute_current_job_workspace>
  allowed_search_roots:
    - <absolute_exact_current_repo_or_worktree>
    - <absolute_exact_task_checkout>
    - <absolute_exact_host_checkout>
  optional_ephemeral_root: null
  forbidden_recursive_search_roots:
    - /mnt/data
    - /home
    - /tmp
    - /
  missing_input_action: fail_closed_missing_input
```

`clone_destination` is a write destination, not a search root. It becomes an
allowed root only when it already is an explicitly dispatched repo/worktree;
otherwise clone first, verify identity, and declare the resulting exact
checkout. Replace all placeholders with resolved paths and omit roots the role
does not need. A broad forbidden parent does not forbid a declared exact
descendant, but it forbids searching siblings or the parent to discover inputs.

`optional_ephemeral_root` is absent by default. When temporary material is
actually required, the Orchestrator must create the directory first and put its
exact resolved path in the dispatch. The Agent must not guess `<job-id>`, use
`/tmp`, use `/tmp/*`, or scan `/tmp` to locate it.

If a required checkout is absent and its canonical remote, ref, commit, and
tree are supplied, clone the exact remote into the job workspace and verify the
identity. Otherwise report the missing input and stop with
`fail_closed_missing_input`; never widen the roots.

Search behavior is bounded:

- run `rg` only on a declared root or explicit files below it;
- prefer `rg --files`; any `find` must stay inside one declared root and name a
  finite `-maxdepth`;
- do not inspect other sessions' run logs, workspaces, or temporary directories
  to discover authority; an exact dispatched receipt or report path is allowed;
- give each discovery search a 30 seconds default timeout. If it does not
  finish, stop the search and report the missing input or over-broad declared
  root instead of retrying at a filesystem parent.

This is a prompt contract, not a filesystem sandbox, service, or new task
schema. The Orchestrator records the instantiated block in the job handoff.
