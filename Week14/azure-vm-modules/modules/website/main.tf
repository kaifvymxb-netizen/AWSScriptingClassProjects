#Create Storage account

resource "azurerm_storage_account" "storage_account" {

  name                = "staticwebsitekfrasiervan"

  resource_group_name = var.resourceGroupName

  location                 = var.location

  account_tier             = "Standard"

  account_replication_type = "LRS"

  account_kind             = "StorageV2"

  public_network_access_enabled = true

  static_website {

    index_document = "index.html"

  }

}

#The $web container is created automatically by the static_website block above,
#so it is imported into state rather than created, then given public blob access.
resource "azurerm_storage_container" "container" {

  name                  = "$web"

  storage_account_name  = azurerm_storage_account.storage_account.name

  container_access_type = "blob"

}

#Add index.html to blob storage

resource "azurerm_storage_blob" "example" {

  name                   = "index.html"

  storage_account_name   = azurerm_storage_account.storage_account.name

  storage_container_name = azurerm_storage_container.container.name

  depends_on             = [azurerm_storage_container.container]

  type                   = "Block"

  content_type           = "text/html"

  source_content         = "<h1>This is static content for Kai Frasier Van website</h1>"

}
