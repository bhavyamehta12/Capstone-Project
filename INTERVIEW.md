# AssetDesk interview walkthrough

1. Start the project with `Start.cmd`. Open the Inventory or Equipment page as Employee or IT Support. Choose **Request new asset**, select available equipment and explain why you need it.
2. Open Inventory as Admin. Review the pending request and approve or reject it with a note. Approval assigns the asset in the same database transaction. Rejection leaves custody unchanged.
3. Sign back in as the requester. Check the decision and personal equipment. Other employees cannot see the request.

| Show | What to explain |
|---|---|
| README.md | Setup, architecture and database diagram |
| docs/PRESENTATION.md | Capstone presentation |
| frontend/src/AssetRequests.jsx | Request form, review panel and decision history |
| app/api/assets.py | Requester-specific listing and admin-only decision endpoint |
| app/services/assets.py | Validation, row locking, assignment, notification and audit |
| app/models/__init__.py and alembic/versions/006_new_asset_requests.py | Persistent custody and request states |
| tests/test_new_requests.py | Both requester roles, forbidden decisions, privacy, approval, rejection and duplicate review |
| docker-compose.yml | Local service packaging |

Use fictional accounts. Open the guide and the files above directly when screen sharing. Keep private environment files, generated credentials, database files and logs off screen.
