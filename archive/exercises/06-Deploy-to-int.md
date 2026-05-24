# Deploy to INT

In this exercise, you will deploy the application to the **INT** environment.

## Prerequisites

You must have the following prerequisites in place before you can proceed with this exercise:
- The application has been built and tested successfully in `dev`
- Code has been pushed successfully to the main branch

## Create Workflow File

Create a new file in the `.github/workflows` folder called `deploy-int.yml` and add the following content:  
**Note:** You will need to change the contents of the `test-suite` job to run your tests

```yaml
---
name: CD - INT

on:
  workflow_dispatch:

env:
  ENV_NAME: int

jobs:
  deploy-image:
    name: Build Image and Publish to JFrog
    runs-on: ss-prod-dev
    environment: int
    permissions:
      contents: read
      deployments: write
      issues: write
      packages: write
      actions: write
    timeout-minutes: 60
    steps:
      # Checkout the code
      - name: Checkout Code
        uses: actions/checkout@v4

      # Login to artifactory
      - name: Login to Artifactory
        uses: docker/login-action@v3
        with:
          registry: fico-platform-development.repo.prod.us-west-2.aws.fico.com
          username: ${{ vars.SVC_PROGRAMBLUE_JFROG_USERNAME }}
          password: ${{ secrets.SVC_PROGRAMBLUE_JFROG_TOKEN }}
      
      # Set the ORG_NAME and REPO_NAME environment variables
      - name: Set Org name and Repo name to lowercase
        run: |
          # Convert the ORG_NAME to lowercase
          ORG_NAME=$(echo "${GITHUB_REPOSITORY}" | cut -d'/' -f1 | cut -d'"' -f2 | tr '[:upper:]' '[:lower:]')
          # Convert the REPO_NAME to lowercase
          REPO_NAME=$(echo "${GITHUB_REPOSITORY}" | cut -d'/' -f2 | cut -d'"' -f1 | tr '[:upper:]' '[:lower:]')
          # Set the ORG_NAME and REPO_NAME environment variables
          echo "ORG_NAME=${ORG_NAME}" >> "${GITHUB_ENV}"
          echo "REPO_NAME=${REPO_NAME}" >> "${GITHUB_ENV}"

      # Set up Docker Build context
      - name: Set up Docker Context for Buildx
        id: buildx-context
        run: |
          docker context create builder

      # Set up Docker Buildx
      - name: Set up Docker Buildx
        id: buildx
        uses: docker/setup-buildx-action@v3
        with:
          endpoint: builder

      # Build and Push the Image
      - name: Build and Push Image
        uses: docker/build-push-action@v5
        with:
          context: .
          file: ./Dockerfile
          load: false
          push: true
          secrets: |
            GITHUB_TOKEN=${{ secrets.GITHUB_TOKEN }}
          tags: |
           fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github/${{ env.ORG_NAME }}/${{ env.REPO_NAME }}:latest

  # Test the built image
  test-suite:
    name: Test Suite
    runs-on: ss-prod-dev
    needs: [ deploy-image ]
    environment: int
    steps:
      # Run Functional Tests
      - name: Run Functional Tests
        run: |
          echo "Running Functional Tests"
          #echo "Functional Tests Failed"
          #exit 1
      
      # Run Capability Tests
      - name: Run Capability Tests
        run: |
          echo "Running Capability Tests"
          #echo "Capability Tests Passed"

  helm-deploy-int:
    permissions:
      id-token: write
      contents: read
    name: 1ES Enablement Demo - Helm Deploy - int
    needs: [ deploy-image, test-suite ]
    uses: FICO-Labs/shared-workflows/.github/workflows/helm.yml@main
    secrets: inherit
    with:
      NAMESPACE: fico-1es-enablement
      AWS_ENVIRONMENT: int
      ENV_NAME: int
      HELM_COMMAND: upgrade
      HELM_RELEASE: 1es-enablement-demo-helm-release
      HELM_PATH: helm-charts
      HELM_VALUES: values-int.yaml
      HELM_PARAMS: "--set global.image.tag=${{github.sha}}"
    
  notify:
    name: Notify
    runs-on: ss-prod-dev
    needs: [ deploy-image, test-suite, helm-deploy-int ]
    steps:
      # Create Issue on Failure
      - name: Create Issue on Failure
        uses: actions/github-script@v7
        if: failure()
        with:
          github-token: ${{secrets.GITHUB_TOKEN}}
          script: |
            const create = await github.rest.issues.create({
              owner: context.repo.owner,
              repo: context.repo.repo,
              title: "Failed to deploy to int environment",
              body: "Automation has failed us!\nMore information can be found at:\n - ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}",
              assignees: [
                "lucasgravley_fico"
              ]
            })
      
      # # Create Jira Defect on Failure
      # - name: Create Jira issue
      #   if: failure()
      #   id: create-jira-issue
      #   uses: FICO-Labs/actions-atljira@v1
      #   with:
      #     summary: Build failed to deploy to ${{ env.ENV_NAME }}, please investigate
      #     project: F1ES
      #     issue-type: Defect
      #     server-url: ${{ vars.JIRA_SERVER_URL }}
      #     api-token: ${{ secrets.JIRA_API_TOKEN }}
      #   env:
      #     GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          
      # # Get the issue key
      # - name: Get the issue key
      #   if: failure()
      #   run: echo ${{ steps.create-jira-issue.outputs.issue-key }}
```

## Workflow File Explanation

This workflow will automatically deploy the application to the **INT** environment when a user manually triggers the workflow to run. The workflow consists of the following steps:

- Checkout the code from the main branch
- Login to JFrog Artifactory
- Set the ORG_NAME and REPO_NAME environment variables
  - Docker registry only likes lowercase names
- Set up the Docker Build context
- Build and push the Docker image to JFrog Artifactory
- Run any and all testing that needs to be completed for **INT**
- Deploy the application to the **INT** environment using Helm
- Notify the team in case of a failure
