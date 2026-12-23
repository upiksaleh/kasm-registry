variable "CORE" {
  default = "ubuntu-noble"
}
variable "WORKSPACE" {
  default = "desktop"
}
variable "VARIANT" {
  default = "zsh"
}
variable "OMZ_REVISION" {
  default = null
}
variable "OMZ_SHA256" {
  default = null
}

group "default" {
  targets = ["workspace"]
}

target "core" {
  context = "images"
  dockerfile = "core/${CORE}/Dockerfile"
  tags = ["codeupid/kasm-core-${CORE}:local"]
}

target "workspace" {
  context = "images"
  dockerfile = "workspaces/${WORKSPACE}/Dockerfile"
  contexts = { codeup-core = "target:core" }
  args = {
    BASE_IMAGE = "codeup-core"
    CORE = CORE
    WORKSPACE = WORKSPACE
    VARIANT = VARIANT
    OMZ_REVISION = OMZ_REVISION
    OMZ_SHA256 = OMZ_SHA256
  }
  tags = ["codeupid/kasm-${CORE}-${WORKSPACE}-${VARIANT}:local"]
}

variable "STANDALONE" {
  default = ""
}

target "standalone" {
  context = "images/${STANDALONE}"
}
