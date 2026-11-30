# website module

Creates a static website hosted in Azure Storage.

This module provisions:

- An **Azure Storage Account** (`StorageV2`, `Standard` tier, `LRS` replication) with
  `public_network_access_enabled` turned on and static website hosting enabled,
  using `index.html` as the index document.
- A **storage container** named `web` with `blob` access type, so blobs inside it are
  publicly readable.
- An **`index.html` blob** uploaded into that container from inline content, served as
  `text/html`.

## Usage

```hcl
module "website" {
  source = "./modules/website"

  resourceGroupName = var.resourceGroupName
  location          = var.location
}
```

## Inputs

| Name | Description | Type | Required |
|------|-------------|------|----------|
| `resourceGroupName` | Name of the existing resource group to deploy into | `string` | yes |
| `location` | Azure region for the storage account (e.g. `eastus`) | `string` | yes |

## Outputs

| Name | Description |
|------|-------------|
| `url` | ID of the uploaded `index.html` blob — the URL to access the static website |

## Notes

- A provider is intentionally **not** declared here; it is inherited from the calling
  (parent) module, which supplies `azurerm` along with the subscription.
- The storage account name must be globally unique, lowercase, and 3-24 alphanumeric
  characters. It is currently hard-coded as `staticwebsitekfrasiervan`.
- Because blob access type is `blob` and public network access is enabled, the hosted
  `index.html` is reachable at the account's static website endpoint.
