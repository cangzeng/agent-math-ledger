# CI method-gate selftest fixture (tampered judge)

```method-receipt
{
  "schema": "aml-method-receipt/v1",
  "method_id": "ci-selftest-badjudge",
  "pinned_command": "python3 -c \"print('ci-selftest-ok')\"",
  "pinned_environment": "python3 stdlib; CI selftest fixture",
  "expected_exit_code": 0,
  "expected_stdout_sha256": "25df924ae0749002779b6b71445c851c168b7be4ac1f24931cd9192d9fe11228",
  "scope": "CI selftest fixture only; do not merge"
}
```