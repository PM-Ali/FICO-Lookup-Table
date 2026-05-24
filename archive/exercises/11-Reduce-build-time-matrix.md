# Advanced GitHub Actions: Matrix Strategy

In this excerise, you will learn how to use a matrix strategy in **GitHub Actions**. The `matrix strategy` lets you use variables in a single job definition to automatically create multiple job runs that are based on the combinations of the variables.These jobs run `in parallel`.
There are several use cases where you can use `matrix strategy`
- Test your code in multiple versions of a langugae 
- Test on multiple operating systems
- Deploy to multiple environments

**Note:** You can use this technique to run multiple jobs in parallel with different configurations.

## Prerequisites

- **GitHub** account
- Repository with code

## Create Workflow File

Create a new file in the `.github/workflows` folder called `matrix-scan.yml`
In this file we aim to test java application across different JDK versions and databases

```yml
---
name: Matrix Scan Java CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ss-prod-dev
    strategy:
      matrix:
        jdk: [8, 11, 17]
        database: [mysql, postgres]
      fail-fast: false

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up JDK ${{ matrix.jdk }}
        uses: actions/setup-java@v3
        with:
          java-version: ${{ matrix.jdk }}

      - name: Install dependencies
        run: mvn install -DskipTests

      - name: Run database setup
        run: |
          if [ "${{ matrix.database }}" == "mysql" ]; then
            echo "Setting up MySQL";
            # Start MySQL
          elif [ "${{ matrix.database }}" == "postgres" ]; then
            echo "Setting up PostgreSQL";
            # Start PostgreSQL
          fi

      - name: Run tests
        env:
          DB_TYPE: ${{ matrix.database }}
        run: mvn test
```

## Running the job

Once you have added the workflow file, you can push the changes to the any branch. The workflow will automatically run the jobs in parallel.