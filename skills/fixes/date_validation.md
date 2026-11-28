---
unit: u1
date: 2023-10-27
---
Pydantic `date` field fails validation when provided with a string from a JSON request in some FastAPI/Pydantic versions or configurations if not handled properly. Using `Union[date, str]` ensures that the API accepts the date as a string and lets the database layer handle it or converts it explicitly.
