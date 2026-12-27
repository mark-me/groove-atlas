#!/bin/bash
# Says what docker-image.yml has to build: the branch or release tag that was pushed, or else the
# newest release; for which processors, and the tags of the image, one per line. Without a release
# it says nothing, and nothing is built.
#
# Reads GITHUB_EVENT_NAME, GITHUB_REF_TYPE, GITHUB_REF_NAME and IMAGE; writes ref, version,
# platforms and tags to GITHUB_OUTPUT.
set -euo pipefail

# The releases, the newest first; not a version such as v2.0.0-rc.1
releases() { git tag --list 'v*' --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' || true; }
# The newest release of those that start with this
newest() { releases | awk -v start="$1" 'index($0, start) == 1 { print; exit }'; }

if [[ "$GITHUB_EVENT_NAME" == push && "$GITHUB_REF_TYPE" == branch ]]; then
  {
    echo "ref=refs/heads/$GITHUB_REF_NAME"
    echo "version=$GITHUB_REF_NAME"
    echo "platforms=linux/amd64"
    echo "tags=$IMAGE:$GITHUB_REF_NAME"
  } >> "$GITHUB_OUTPUT"
  echo "Building the branch $GITHUB_REF_NAME"
  exit 0
fi

if [[ "$GITHUB_EVENT_NAME" == push ]]; then
  tag=$GITHUB_REF_NAME
else
  tag=$(newest v)
  if [[ -z "$tag" ]]; then
    echo "There is no release to build"
    exit 0
  fi
fi

version=${tag#v}
major=${version%%.*}
minor=$(cut -d. -f1,2 <<< "$version")
tags=()
if [[ "$GITHUB_EVENT_NAME" == push ]]; then tags+=("$IMAGE:$version"); fi
if [[ "$(newest "v$minor.")" == "$tag" ]]; then tags+=("$IMAGE:$minor"); fi
if [[ "$major" != 0 && "$(newest "v$major.")" == "$tag" ]]; then tags+=("$IMAGE:$major"); fi
if [[ "$(newest v)" == "$tag" ]]; then tags+=("$IMAGE:latest"); fi

{
  echo "ref=refs/tags/$tag"
  echo "version=$version"
  echo "platforms=linux/amd64,linux/arm64"
  echo "tags<<END"
  printf '%s\n' "${tags[@]}"
  echo "END"
} >> "$GITHUB_OUTPUT"
echo "Building $tag as ${tags[*]}"
