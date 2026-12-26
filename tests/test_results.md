# NorthStar – Automated Test Results

## Test Execution

**Command:** `python -m pytest -v`

**Framework:** pytest 9.2.0

**Python:** 3.14.0

**Execution date:** 26 December 2026

## Results

| Test Case | Result |
|---|---|
| Dataset ingestion | PASSED |
| Incident detection returns list | PASSED |
| Incident structure validation | PASSED |
| Partial pipeline load detection | PASSED |
| Duplicate order detection | PASSED |
| Payment mismatch detection | PASSED |
| Schema drift detection | PASSED |
| Late-arriving data detection | PASSED |
| Data quality breach detection | PASSED |

## Summary

- Total tests executed: 9
- Passed: 9
- Failed: 0
- Overall status: ALL TESTS PASSED

## Conclusion

All nine automated tests passed successfully. The tests cover dataset ingestion, incident detection, incident structure validation and all six incident-detection rules.

These results confirm that the tested functionality works for the supplied test inputs. Additional acceptance testing is still required for replay idempotency, exact payment amount reconciliation, watermark/backfill behavior, AI fallback and recovery approval workflows.