-- Neovim LSP configuration for test-tool project
-- Place this in your Neovim config or source it

local lspconfig = require('lspconfig')
local capabilities = require('cmp_nvim_lsp').default_capabilities()

-- Python LSP (pyright)
lspconfig.pyright.setup({
  capabilities = capabilities,
  on_attach = function(client, bufnr)
    -- Enable formatting on save
    vim.api.nvim_create_autocmd('BufWritePre', {
      buffer = bufnr,
      callback = function()
        vim.lsp.buf.format({ async = false })
      end
    })
  end,
  settings = {
    python = {
      analysis = {
        typeCheckingMode = "basic",
        autoSearchPaths = true,
        useLibraryCodeForTypes = true,
        diagnosticMode = "workspace",
        inlayHints = {
          functionReturnTypes = true,
          variableTypes = true,
        },
      },
      pythonPath = "venv/Scripts/python.exe",
    },
  },
  root_dir = lspconfig.util.root_pattern('pyproject.toml', 'setup.py', 'requirements.txt', '.git'),
})

-- Ruff LSP for linting and formatting
lspconfig.ruff_lsp.setup({
  capabilities = capabilities,
  on_attach = function(client, bufnr)
    -- Disable hover in favor of Pyright
    client.server_capabilities.hoverProvider = false
  end,
  init_options = {
    settings = {
      args = {"--line-length=88"},
    },
  },
})

-- Key mappings for LSP
vim.keymap.set('n', 'gd', vim.lsp.buf.definition, { desc = 'Go to definition' })
vim.keymap.set('n', 'gr', vim.lsp.buf.references, { desc = 'Go to references' })
vim.keymap.set('n', 'gi', vim.lsp.buf.implementation, { desc = 'Go to implementation' })
vim.keymap.set('n', 'K', vim.lsp.buf.hover, { desc = 'Hover documentation' })
vim.keymap.set('n', '<leader>rn', vim.lsp.buf.rename, { desc = 'Rename symbol' })
vim.keymap.set('n', '<leader>ca', vim.lsp.buf.code_action, { desc = 'Code actions' })
vim.keymap.set('n', '<leader>ff', function() vim.lsp.buf.format({ async = true }) end, { desc = 'Format buffer' })

-- Auto-format on save with black
vim.api.nvim_create_autocmd('BufWritePre', {
  pattern = '*.py',
  callback = function()
    vim.lsp.buf.format({ async = false })
  end,
})

-- Diagnostic configuration
vim.diagnostic.config({
  virtual_text = true,
  signs = true,
  underline = true,
  update_in_insert = false,
  severity_sort = true,
})

-- Highlight references on hover
vim.cmd([[
  augroup lsp_document_highlight
    autocmd!
    autocmd CursorHold <buffer> lua vim.lsp.buf.document_highlight()
    autocmd CursorMoved <buffer> lua vim.lsp.buf.clear_references()
  augroup END
]])