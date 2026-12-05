"""The per-language public-surface extractor over text, no filesystem."""

import pytest

from sdkfit.surface.extract import extract_surface


@pytest.mark.parametrize(
    ("language", "text", "expected"),
    [
        (
            "python",
            "def charge(amount: int) -> str:\n"
            "    return str(amount)\n"
            "\n"
            "async def fetch() -> None:\n"
            "    pass\n"
            "\n"
            "def _hidden():\n"
            "    pass\n"
            "\n"
            "class Client:\n"
            "    def send(self, url: str) -> bool:\n"
            "        return True\n"
            "\n"
            "    def _secret(self):\n"
            "        pass\n"
            "\n"
            "class _Internal:\n"
            "    pass\n",
            {
                "charge": "def charge(amount: int) -> str",
                "fetch": "async def fetch() -> None",
                "Client": "class Client",
                "Client.send": "def send(self, url: str) -> bool",
            },
        ),
        (
            "ts",
            "export function greet(name: string): string { return name; }\n"
            "export class Client {\n"
            "  public charge(amount: number): void {}\n"
            "  private secret(): void {}\n"
            "}\n"
            "export interface User { id: string }\n"
            "export type Id = string;\n"
            "export const VERSION = \"1\";\n"
            "function hidden() {}\n",
            {
                "greet": "export function greet(name: string): string",
                "Client": "export class Client",
                "Client.charge": "charge(amount: number): void",
                "User": "export interface User { id: string }",
                "Id": "export type Id = string;",
                "VERSION": "const VERSION",
            },
        ),
        (
            "go",
            "package pkg\n"
            "\n"
            "func Charge(amount int) string { return \"\" }\n"
            "func hidden() {}\n"
            "\n"
            "type Client struct { Name string }\n"
            "type secret struct{}\n"
            "\n"
            "func (c *Client) Send(url string) error { return nil }\n"
            "func (c *Client) reset() {}\n",
            {
                "Charge": "func Charge(amount int) string",
                "Client": "type Client struct",
                "Client.Send": "func (c *Client) Send(url string) error",
            },
        ),
        (
            "rust",
            "pub fn greet(name: &str) -> String { name.into() }\n"
            "fn hidden() {}\n"
            "\n"
            "pub struct Client { pub name: String }\n"
            "struct Secret;\n"
            "\n"
            "impl Client {\n"
            "    pub fn send(&self, url: &str) -> bool { true }\n"
            "    fn reset(&self) {}\n"
            "}\n",
            {
                "greet": "pub fn greet(name: &str) -> String",
                "Client": "pub struct Client",
                "Client.send": "pub fn send(&self, url: &str) -> bool",
            },
        ),
        (
            "csharp",
            "namespace Shop {\n"
            "  public class Client {\n"
            "    public string Name { get; set; }\n"
            "    public void Charge(int amount) { }\n"
            "    private void Secret() { }\n"
            "  }\n"
            "  internal class Hidden { }\n"
            "}\n",
            {
                "Client": "public class Client",
                "Client.Name": "public string Name",
                "Client.Charge": "public void Charge(int amount)",
            },
        ),
    ],
)
def test_the_public_surface_is_extracted(language, text, expected):
    surface = extract_surface(text, language)

    assert set(surface) == set(expected)
    for name, fragment in expected.items():
        assert fragment in surface[name]


def test_an_unparseable_python_file_has_no_surface():
    assert extract_surface("def broken(:\n", "python") == {}


def test_an_unparseable_tree_sitter_file_has_no_surface():
    assert extract_surface("function ( {", "ts") == {}
