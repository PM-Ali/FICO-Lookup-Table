# Advanced GitHub Action - Caching

Caching dependencies help to speed up workflows and make them efficient, you can create and use caches for dependencies and other commonly reused files

## GitHub `cache` action
Jobs on Github-hosted runners start in a clean runner image and must download dependencies each time, causing increased network utilization,longer runtime and increased cost. GitHub can cache files you frequently use in workflows.
GitHub `cache` action creates and restores a cache identified by a unique `key`.When the action finds a cache that exactly matches the key, the action restores the cached files to the`path` you configure. You can optionally provide a list of `restore-keys` to use in case the `key` doesn't match an existing cache.

Cache hit is when there is a exact match to the provided`key`
Cache miss is if no cache exactly matches the provided `key`
On cache miss , the action automatically creates a new cache of the job completes successfully. The new cache will use the `key`provided and contains the files you specify in `path`

## Example
```yml
---
name: Caching with Java

on: [push, pull_request]

jobs:
  test:
    runs-on: ss-prod-dev

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: 17
          distribution: 'temurin'
          cache: 'maven'

      - name: Cache Maven Dependencies
          uses: actions/cache@v2
          with:
            path: ~/.m2/repository
            key: ss-prod-dev-maven-${{ hashFiles('**/pom.xml') }}
            restore-keys: |
              ss-prod-dev-maven

      - name: Install dependencies
        run: mvn install -DskipTests

      - name: Run tests
        env:
          DB_TYPE: ${{ matrix.database }}
        run: mvn test
```