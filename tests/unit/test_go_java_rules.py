from pathlib import Path

from packages.scanners.base import ScanContext
from packages.scanners.builtin_sast import BuiltinSastScanner

GO_SRC = """
package main

import (
    "crypto/md5"
    "crypto/tls"
    "database/sql"
    "fmt"
    "os/exec"
)

func run(cmd, name string, db *sql.DB) {
    exec.Command("sh", "-c", cmd)
    db.Query(fmt.Sprintf("SELECT * FROM users WHERE name = '%s'", name))
    db.Query("SELECT * FROM users WHERE name = '" + name + "'")
    _ = tls.Config{InsecureSkipVerify: true}
    _ = md5.New()
    password := "super-secret-password-value"
    _ = password
}
"""

JAVA_SRC = """
import java.io.ObjectInputStream;
import java.security.MessageDigest;
import javax.crypto.Cipher;
import javax.naming.InitialContext;

public class Demo {
    void run(String name, java.sql.Statement st, String script) throws Exception {
        Runtime.getRuntime().exec(name);
        new ProcessBuilder(name);
        st.executeQuery("SELECT * FROM users WHERE name = '" + name + "'");
        ObjectInputStream in = new ObjectInputStream(null);
        Cipher.getInstance("DES");
        MessageDigest.getInstance("MD5");
        new InitialContext().lookup("ldap://x/" + name);
        String password = "super-secret-password-value";
    }
}
"""


def test_go_rules(tmp_path: Path) -> None:
    (tmp_path / "main.go").write_text(GO_SRC, encoding="utf-8")
    findings = BuiltinSastScanner().scan(ScanContext(repo_path=tmp_path, repo_name="demo", run_id="r1"))
    cats = {f.category for f in findings}
    assert {"command-injection", "sql-injection", "tls", "weak-crypto", "hardcoded-secret"} <= cats
    assert all(f.location.path == "main.go" for f in findings)


def test_java_rules(tmp_path: Path) -> None:
    (tmp_path / "Demo.java").write_text(JAVA_SRC, encoding="utf-8")
    findings = BuiltinSastScanner().scan(ScanContext(repo_path=tmp_path, repo_name="demo", run_id="r1"))
    cats = {f.category for f in findings}
    assert {
        "command-injection",
        "sql-injection",
        "deserialization",
        "weak-crypto",
        "code-injection",
        "hardcoded-secret",
    } <= cats
    assert any(f.cwe == "CWE-917" for f in findings)
    assert any(f.cwe == "CWE-327" for f in findings)
