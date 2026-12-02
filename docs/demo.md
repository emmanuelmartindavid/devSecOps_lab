# SecureOps portfolio demonstration

Use a disposable local database only. Start the application using the root README and create an admin with the interactive CLI. Populate five synthetic scenarios, spanning different severities and lifecycle stages:

```sh
docker compose exec api python -m app.seed_demo --admin admin --confirm-demo
```

The command skips previously created fixture titles, records audit history and refuses to run when SECUREOPS_ENV=production. It never creates credentials, deletes records or connects to a remote service on its own.

Suggested walkthrough: sign in, filter critical or open incidents, inspect one incident and its audit history, assign it and advance its status. Open Grafana to see HTTP activity and webhook queue metrics. Sign out and demonstrate the viewer role if a viewer account has been created. All displayed records must be synthetic.

Browser CI captures a screenshot after exercising the real incident lifecycle. Find it under the artifacts for a successful Browser integration run.
