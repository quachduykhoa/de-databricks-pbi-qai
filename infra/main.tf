terraform {
  required_providers {
    databricks = {
      source = "databricks/databricks"
    }
  }
}

variable "env" {
  type    = string
  default = "prod"
}

resource "databricks_catalog" "dshop" {
  name    = "${var.env}_dshop"
  comment = "Catalog cho hệ thống D_SHOP_FLC (${var.env})"
}

resource "databricks_schema" "gold" {
  catalog_name = databricks_catalog.dshop.name
  name         = "gold_dshop"
}

resource "databricks_group" "bi_viewers" {
  display_name = "bi_viewers_${var.env}"
}
