# Advanced GitHub Actions: Matrix Strategy

In this excerise, you will learn how to use a matrix strategy in **GitHub Actions**. The `matrix strategy` allows you to run job(s) `in parallel` with different configurations. This is useful when you want to test your code against multiple versions of a language, library, or operating system. It is also helpful to scan multiple images for vulnerabilities. We will use this to showcase how we can scan multiple images in parallel using **Trivy**.

**Note:** You can use this technique to run multiple jobs in parallel with different configurations.

## Prerequisites

- **GitHub** account
- Repository with code
- Building or testing multiple objects (images, libraries, etc.) in parallel

## Create Workflow File

**Note:** You will need to remove the file `SCI007-Image-Scanning.yml` **OR** update the file with these contents.

Create a new file in the `.github/workflows` folder called `matrix-scan-trivy.yml` **OR** update  `SCI007-Image-Scanning.yml` and add the following content:

```yml
---
name: Matrix Scan Trivy

on:
  push:
    branches: main

  workflow_dispatch:

env:
  STANDARD_REGISTRY: "fico-platform-development.repo.prod.us-west-2.aws.fico.com"

jobs:
  # This will list the images to be scanned
  list-images:
    name: List Images
    runs-on: [ ss-prod-dev ]
    outputs:
      images: ${{ steps.call-shared-composite-main.outputs.IMAGELIST }}
    steps:
      # Checkout the code
      - name: Checkout
        uses: actions/checkout@v4

      # Build a list of the images to scan fromn the local config file
      - name: List Images
        id: call-shared-composite-main
        uses: FICO-Labs/shared-workflows/.github/actions/list-images@main
        with:
          file: "docker-config.yml"
          key: "docker"

      # Debug the output
      - id: echo-output-debug-MAIN
        run: |
          echo "steps.call-shared-composite-main.outputs.images ${{ steps.call-shared-composite-main.outputs.images }} "
          echo "JSON steps.call-shared-composite-main.outputs.images ${{ toJson( steps.call-shared-composite-main.outputs.images ) }}"
  
  build-test-push:
    name: Build, Test, and Push - ${{ matrix.image }}
    runs-on: ss-prod-dev
    needs: list-images
    strategy:
      matrix:
        image: ${{ fromJSON(needs.list-images.outputs.images) }}
      fail-fast: false
    steps:
      # Checkout the code
      - name: Checkout
        uses: actions/checkout@v4
      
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
      
      - name: remove version from name and get location
        run: |
          IMAGE_NAME=$(echo "${{ matrix.image }}" | cut -d':' -f1)
          IMAGE_VERSION=$(echo "${{ matrix.image }}" | cut -d':' -f2)
          LOCATION=''
          echo "IMAGE_NAME=${IMAGE_NAME}" >> "${GITHUB_ENV}"
          echo "IMAGE_VERSION=${IMAGE_VERSION}" >> "${GITHUB_ENV}"
          # Check the image name for location
          if [[ "${IMAGE_NAME}" == "1es-enablement-demo-app-a" ]]; then
            LOCATION='.'
            echo "LOCATION=${LOCATION}" >> "${GITHUB_ENV}"
          elif [[ "${IMAGE_NAME}" == "1es-enablement-demo-app-b" ]]; then
            LOCATION='additional_objects'
            echo "LOCATION=${LOCATION}" >> "${GITHUB_ENV}"
          fi

      # Set up Docker Build context
      - name: Set up Docker Context for Buildx
        id: buildx-context
        run: |
          docker context create ${{ env.IMAGE_NAME }}

      # Set up Docker Buildx
      - name: Set up Docker Buildx
        id: buildx
        uses: docker/setup-buildx-action@v3
        with:
          endpoint: ${{ env.IMAGE_NAME }}

      # Log into the Docker registry
      - uses: docker/login-action@v2
        with:
          registry: ${{ env.STANDARD_REGISTRY }}
          username: ${{ vars.SVC_1ES_GH_ACTIONS_JFROG_USERNAME }}
          password: ${{ secrets.SVC_1ES_GH_ACTIONS_JFROG_TOKEN }}

      # Build and Tag the Image
      - name: Build and Tag Image
        run: |
          # cd into the ${{ env.LOCATION }}
          cd ${{ env.LOCATION }} || exit 1
          docker build -t fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github/${{ env.ORG_NAME }}/${{ env.IMAGE_NAME }}:${{ env.IMAGE_VERSION }} .

      # Push the Docker images
      - name: Push Docker Images
        run: |
          docker push fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github/${{ env.ORG_NAME }}/${{ env.IMAGE_NAME }}:${{ env.IMAGE_VERSION }}

  # This will scan the images in a matrix
  call-reusable-trivy-workflow:
    name:  ${{ matrix.image }}-SCAN
    needs: [list-images, build-test-push]
    runs-on: ss-prod-dev
    strategy:
      matrix:
        image: ${{ fromJSON(needs.list-images.outputs.images) }}
      fail-fast: false

    # Set base permissions for the workflow
    permissions:
      actions: read # for actions/checkout to fetch code
      contents: read # for actions/checkout to fetch code
      issues: write # for github/codeql-action/upload-sarif to upload SARIF results
      pull-requests: write # to write feedback to PR
      security-events: write # for github/codeql-action/upload-sarif to upload SARIF results
    
    steps:
      # Log into the Docker registry
      - uses: docker/login-action@v2
        with:
          registry: ${{ env.STANDARD_REGISTRY }}
          username: ${{ vars.SVC_1ES_GH_ACTIONS_JFROG_USERNAME }}
          password: ${{ secrets.SVC_1ES_GH_ACTIONS_JFROG_TOKEN }}

      - name: remove version from name and get location
        run: |
          # Convert the ORG_NAME to lowercase
          ORG_NAME=$(echo "${GITHUB_REPOSITORY}" | cut -d'/' -f1 | cut -d'"' -f2 | tr '[:upper:]' '[:lower:]')
          IMAGE_NAME=$(echo "${{ matrix.image }}" | cut -d':' -f1)
          IMAGE_VERSION=$(echo "${{ matrix.image }}" | cut -d':' -f2)
          IMAGE_BASE="fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/pb/cicd/github"
          # Set to environment variables
          echo "IMAGE_NAME=${IMAGE_NAME}" >> "${GITHUB_ENV}"
          echo "IMAGE_VERSION=${IMAGE_VERSION}" >> "${GITHUB_ENV}"
          echo "IMAGE_BASE=${IMAGE_BASE}" >> "${GITHUB_ENV}"
          echo "ORG_NAME=${ORG_NAME}" >> "${GITHUB_ENV}"
      
      # Pull ther docker image locally
      - name: Pull Docker Image
        run: docker pull "${{ env.IMAGE_BASE}}/${{ env.ORG_NAME }}/${{ env.IMAGE_NAME }}:${{ env.IMAGE_VERSION }}"

      # Run Trivy Scan
      - name: Run Aquasec Trivy vulnerability scanner
        id: trivy-scan
        # Only run if the docker-tag-and-push was successful
        if: ${{ steps.docker-push.outcome == 'success'}}
        uses: aquasecurity/trivy-action@84384bd6e777ef152729993b8145ea352e9dd3ef
        with:
          # The full name of the image to scan
          image-ref: "${{ env.IMAGE_BASE}}/${{ env.ORG_NAME }}/${{ env.IMAGE_NAME }}:${{ env.IMAGE_VERSION }}"
          # The format of the output
          format: 'sarif'
          # Name of the output file
          output: 'aqua-trivy-results.sarif'
          # The severity of vulnerabilities to report
          severity: 'CRITICAL,HIGH,MEDIUM'
      
      # Run Trivy Scan with Table form
      - name: Run Aquasec Trivy vulnerability scanner HTML results
        id: trivy-scan-table-results
        uses: aquasecurity/trivy-action@master
        with:
          # The full name of the image to scan
          image-ref: "${{ env.IMAGE_BASE}}/${{ env.ORG_NAME }}/${{ env.IMAGE_NAME }}:${{ env.IMAGE_VERSION }}"
          # The format of the output
          format: 'template'
          # Name of the output file
          template: '@/contrib/html.tpl'
          # The severity of vulnerabilities to report
          severity: 'CRITICAL,HIGH,MEDIUM'
          # The GitHub PAT to upload the results
          github-pat: ${{ secrets.GITHUB_TOKEN }}
          # The output file
          output: 'aqua-trivy-results.html'
      
      # Need to validate the file exists before uploading
      - name: Validate Aquasec Trivy scan results
        id: validate-trivy-scan-results
        if: ${{ steps.trivy-scan.outcome == 'success' }}
        run: |
          if [ ! -f aqua-trivy-results.sarif ]; then
            echo "Failed to find Trivy scan results file:[aqua-trivy-results.sarif]"
            echo "Please check the logs for:[Run Trivy vulnerability scanner] above."
            echo "The step does not fail on error as it would error when a severity is found."
            exit 1
          fi
      
      # Upload Trivy scan results to GitHub Security tab
      - name: Upload Aquasec Trivy scan results to GitHub Security tab
        # only run if the trivy-scan was successful
        if: ${{ steps.validate-trivy-scan-results.outcome == 'success' }}
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: 'aqua-trivy-results.sarif'  

      - name: Upload results.html
        if: ${{ steps.trivy-scan.outcome == 'success' }}
        uses: actions/upload-artifact@v4.3.1
        with:
          name: aqua-trivy-results.html
          path: aqua-trivy-results.html

```

### Config File

Create a new file in the `.github` folder called `docker-config.yml` and add the following content:

```yaml
# This config file contains the details of the repo/Images which are built from the MAIN branch of the repository.
jfrog:
  artifactory_server: "fico-platform-development.repo.prod.us-west-2.aws.fico.com"
  prod_artifactory_server: "dmp-docker-release.repo.aws.fico.com"
DockerImages:
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/bff-service"
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/deployment-service"
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/bootstrap"
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/authoring-service"
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/workflow-execution-service"
  - image_tag: "sha"
    image_name: "fico-platform-development.repo.prod.us-west-2.aws.fico.com/fico/platform/composition/bpmn-xml-converter-service"
```

---

## Running the job

Once you have added the workflow file and the configuration file, you can push the changes to the `main` branch. The workflow will automatically run and scan the images in parallel.

Example:

![Parallel Scans](https://github.com/FICO-Labs/1es-enablement-demo/assets/139262917/62bd6770-1993-431f-a67d-306d32b642bd)

---

### Workflow Explanation

- The `build-test-push` job builds multiple Docker images and pushes them to the Docker registry
  - It also logs into artifactory, and tests the images before pushing them.
- The `list-images` job lists the images to be scanned.
  - This uses a configuration file to list the images.
- The `call-reusable-trivy-workflow` job scans the images in a matrix.
  - This will run the `SCI007-Image-Scanning.yml` workflow for each image in the matrix in parallel