from __future__ import annotations

from ...shared.semantic import PrototypeIntent

CI_INTENT_PROTOTYPES = (
    PrototypeIntent(
        name="data_analysis",
        weight=1.2,
        examples=(
            "inspect this dataset and summarize it",
            "turn this spreadsheet into insights",
            "analyze the uploaded table",
            "gera uma analise desses dados",
            "olhe esse arquivo e tire conclusoes",
            "procesa esta hoja de calculo",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="code_execution",
        weight=1.2,
        examples=(
            "run this code and debug the output",
            "execute a python script",
            "calculate this programmatically",
            "rode um script para calcular",
            "faz isso com python",
            "corrija e rode o codigo",
        ),
        threshold=0.24,
    ),
    PrototypeIntent(
        name="continuation",
        weight=1.1,
        examples=(
            "pick up where we left off",
            "continue from the previous result",
            "use the same file as before",
            "continua de onde parou",
            "use o resultado anterior",
            "segue com o mesmo arquivo",
            "continua con el mismo archivo",
        ),
        threshold=0.24,
    ),
)

CI_CONTINUATION_PROTOTYPE = CI_INTENT_PROTOTYPES[2]

CI_WORKLOAD_PROTOTYPES = (
    PrototypeIntent(
        name="heavy_workload",
        weight=4.0,
        examples=(
            "large dataset with many rows",
            "process multiple large files",
            "heavy batch data processing",
            "arquivo grande com muitos registros",
            "base pesada em parquet",
            "millions of rows",
        ),
        threshold=0.24,
    ),
)


__all__ = [
    "CI_CONTINUATION_PROTOTYPE",
    "CI_INTENT_PROTOTYPES",
    "CI_WORKLOAD_PROTOTYPES",
]
