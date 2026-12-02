"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const node_child_process_1 = require("node:child_process");
const os = require("node:os");
const path = require("node:path");
const vscode = require("vscode");
function getSettings() {
    const config = vscode.workspace.getConfiguration("pgAgent");
    return {
        projectPath: config.get("projectPath", "").trim(),
        pythonPath: config.get("pythonPath", "").trim(),
        model: config.get("model", "").trim(),
        schemaFile: config.get("schemaFile", "").trim(),
    };
}
async function resolveProjectPath(configuredPath) {
    const projectPath = configuredPath || vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    if (!projectPath) {
        throw new Error("Abrí la carpeta de PG-Agent en VS Code o configurá pgAgent.projectPath.");
    }
    if (!(await fileExists(path.join(projectPath, "src", "cli.py")))) {
        throw new Error(`No se encontró src/cli.py en el proyecto: ${projectPath}`);
    }
    return path.resolve(projectPath);
}
async function fileExists(filePath) {
    try {
        await vscode.workspace.fs.stat(vscode.Uri.file(filePath));
        return true;
    }
    catch (error) {
        if (error instanceof vscode.FileSystemError &&
            (error.code === "FileNotFound" || error.code === "NotADirectory")) {
            return false;
        }
        throw error;
    }
}
async function resolvePython(projectPath, configuredPath) {
    if (configuredPath) {
        if (path.isAbsolute(configuredPath) ||
            (!configuredPath.startsWith(".") &&
                !configuredPath.includes("/") &&
                !configuredPath.includes("\\"))) {
            return configuredPath;
        }
        return path.resolve(projectPath, configuredPath);
    }
    const candidates = os.platform() === "win32"
        ? [path.join(projectPath, ".venv", "Scripts", "python.exe"), "python"]
        : [path.join(projectPath, ".venv", "bin", "python"), "python3"];
    for (const candidate of candidates) {
        if (!path.isAbsolute(candidate) || (await fileExists(candidate))) {
            return candidate;
        }
    }
    throw new Error("No se encontró Python. Configurá pgAgent.pythonPath.");
}
function generateSql(python, projectPath, requirement, model, schemaFile) {
    const args = ["-m", "src.cli", "ask", requirement, "--plain"];
    if (model) {
        args.push("--model", model);
    }
    if (schemaFile) {
        args.push("--schema", path.resolve(projectPath, schemaFile));
    }
    return new Promise((resolve, reject) => {
        const child = (0, node_child_process_1.spawn)(python, args, {
            cwd: projectPath,
            windowsHide: true,
        });
        let stdout = "";
        let stderr = "";
        child.stdout.setEncoding("utf8").on("data", (chunk) => {
            stdout += chunk;
        });
        child.stderr.setEncoding("utf8").on("data", (chunk) => {
            stderr += chunk;
        });
        child.once("error", (error) => reject(error));
        child.once("close", (code) => {
            if (code !== 0) {
                reject(new Error(stderr.trim() ||
                    stdout.trim() ||
                    `PG-Agent terminó con código ${code ?? "desconocido"}.`));
                return;
            }
            const sql = stdout.trim();
            if (!sql) {
                reject(new Error("PG-Agent terminó sin devolver SQL."));
                return;
            }
            resolve(sql);
        });
    });
}
async function runGenerateSql() {
    const editor = vscode.window.activeTextEditor;
    const originalVersion = editor?.document.version;
    const selection = editor?.selection;
    const selectedText = editor?.document.getText(selection);
    const requirement = await vscode.window.showInputBox({
        prompt: "Describí el SQL o PL/pgSQL que necesitás",
        placeHolder: "Ej.: crear una consulta que liste los pedidos por cliente",
        value: selectedText,
        ignoreFocusOut: true,
    });
    if (requirement === undefined || !requirement.trim()) {
        return;
    }
    const settings = getSettings();
    const projectPath = await resolveProjectPath(settings.projectPath);
    const python = await resolvePython(projectPath, settings.pythonPath);
    const sql = await vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: "PG-Agent está generando y validando SQL",
        cancellable: false,
    }, () => generateSql(python, projectPath, requirement.trim(), settings.model, settings.schemaFile));
    if (editor && selection && originalVersion !== undefined) {
        if (editor.document.version !== originalVersion) {
            throw new Error("El documento cambió mientras se generaba el SQL. Volvé a ejecutar el comando para evitar sobrescribir cambios.");
        }
        const inserted = await editor.edit((editBuilder) => {
            editBuilder.replace(selection, `${sql.trimEnd()}\n`);
        });
        if (!inserted) {
            throw new Error("VS Code no pudo insertar el SQL en el documento activo.");
        }
        return;
    }
    const document = await vscode.workspace.openTextDocument({
        language: "sql",
        content: `${sql.trimEnd()}\n`,
    });
    await vscode.window.showTextDocument(document);
}
function activate(context) {
    const command = vscode.commands.registerCommand("pgAgent.generateSql", async () => {
        try {
            await runGenerateSql();
        }
        catch (error) {
            const message = error instanceof Error ? error.message : String(error);
            void vscode.window.showErrorMessage(`PG-Agent: ${message}`);
        }
    });
    context.subscriptions.push(command);
}
function deactivate() { }
//# sourceMappingURL=extension.js.map