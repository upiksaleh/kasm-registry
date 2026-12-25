variable "CORE" {
  default = "ubuntu-noble"
}
variable "KASM_TAG" {
  default = null
}
variable "CORE_IMAGE" {
  default = "target:core"
}
variable "WORKSPACE" {
  default = "desktop"
}
variable "VARIANT" {
  default = "zsh"
}
variable "FEATURE_VERSIONS" {
  default = null
}
variable "APT_SNAPSHOT" {
  default = null
}

group "default" {
  targets = ["workspace"]
}

target "core" {
  context = "images"
  dockerfile = "core/${CORE}/Dockerfile"
  contexts = { features = "features" }
  args = {
    KASM_TAG = KASM_TAG
    FEATURE_VERSIONS = FEATURE_VERSIONS
    APT_SNAPSHOT = APT_SNAPSHOT
  }
  tags = ["codeupid/kasm-core-${CORE}:local"]
}

target "workspace" {
  context = "images"
  dockerfile = "workspaces/${WORKSPACE}/Dockerfile"
  contexts = {
    codeup-core = CORE_IMAGE
    features = "features"
  }
  args = {
    BASE_IMAGE = "codeup-core"
    CORE = CORE
    WORKSPACE = WORKSPACE
    VARIANT = VARIANT
    FEATURE_VERSIONS = FEATURE_VERSIONS
    APT_SNAPSHOT = APT_SNAPSHOT
  }
  tags = ["codeupid/kasm-${CORE}-${WORKSPACE}-${VARIANT}:local"]
}

variable "STANDALONE" {
  default = ""
}

target "standalone" {
  context = "images/${STANDALONE}"
}
