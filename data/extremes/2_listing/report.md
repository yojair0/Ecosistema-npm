# Point 3, listing of the tarballs (coverage)

Read in streaming only: no file of the packages was extracted or stored.

| Pass | Status | Tarballs |
|---|---|---|
| final | not_found | 1 |
| final | ok | 452 |
| main | not_found | 4 |
| main | ok | 5,699 |

Main pass complete: yes. Final pass complete: yes.

## Own checks

| Check | Result | Detail |
|---|---|---|
| One row per name-version pair of the list | ok | 6,156 rows for 6,156 pairs |
| The statuses add up to the total | ok | {'ok': 6151, 'not_found': 5} |
| Those over 50 MB were listed in the final pass | ok | 453 in the final pass |
| The listed files add up to what each package says | ok |  |
| No column stores file contents | ok | name, version, path, size, kind, hash, nm_version |
