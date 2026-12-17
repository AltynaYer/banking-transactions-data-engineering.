# Publish to your GitHub account

Create an empty repository named `banking-transactions-data-engineering` in your AltynaYer
account (without adding README, license or .gitignore). Keep it private until you have
reviewed the code and can explain the pipeline. Attach the project ZIP in this conversation
or tell the assistant that the empty repo is ready; the GitHub connector can upload the
tracked source and documentation once it has access to that repo.

Alternative: unzip the archive, open a terminal in the project folder and run:

```bash
git init -b main
git add .
git commit -m "Build banking transactions data engineering portfolio prototype"
git remote add origin https://github.com/AltynaYer/banking-transactions-data-engineering.git
git push -u origin main
```

A .gitignore excludes full generated data and output, while the sample and generator are
tracked. When GitHub Actions runs, review BOTH jobs. A pending/failed test is not proof of
success. The remote may require a GitHub login and authorization.
