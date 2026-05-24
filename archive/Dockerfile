#######################################
#######################################
###### Dockerfile to run DEMO APP #####
#######################################
#######################################

##################
# Get base image #
##################
FROM python:3.12.0-alpine3.17

################################
# Set ARG values used in Build #
################################
ARG GIT_SIZER_VERSION='1.5.0'
ARG ORG_NAME='FICO-labs'
ARG REPO_NAME='1es-enablement-demo'

####################
# Run APK installs #
####################
RUN sed -i 's/https/http/' /etc/apk/repositories &&\
    apk add --no-cache \
    bash \
    ca-certificates \
    coreutils \
    curl \
    file \
    git \
    git-lfs \
    jq \
    nodejs \
    npm \
    openssl

#########################################
# Label the instance and set maintainer #
#########################################
LABEL com.github.actions.name="FICO $REPO_NAME" \
    com.github.actions.description="Demo Repo" \
    com.github.actions.icon="code" \
    com.github.actions.color="blue" \
    maintainer="FICO DevOps <fico_devops@fico.com>" \
    org.opencontainers.image.authors="FICO DevOps <fico_devops@fico.com>" \
    org.opencontainers.image.url="https://github.com/$ORG_NAME/$REPO_NAME" \
    org.opencontainers.image.source="https://github.com/$ORG_NAME/$REPO_NAME" \
    org.opencontainers.image.documentation="https://github.com/$ORG_NAME/$REPO_NAME" \
    org.opencontainers.image.vendor="FICO" \
    org.opencontainers.image.description="Demo Repo for 1ES Enablement"

#############################
# Copy scripts to container #
#############################
COPY app.js /action/app,js
COPY package.json /action/package.json

###################
# Install the app #
###################
RUN cd /action && npm install

#######################
# Set the entry point #
#######################
ENTRYPOINT ["node", "/action/app.js"]

