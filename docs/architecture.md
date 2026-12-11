# Architecture

`pypi-auto-publish` follows Clean Architecture paired with an in-process CQRS mediator and `inject` dependency injection. Dependencies point strictly inward toward `domain/`.

---

## Layers
| Layer            | Path                                    | Responsibility                                                                                                                          | Allowed Dependencies                           |
|------------------|-----------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------|
| Domain           | `src/pypi_auto_publish/domain/`         | Pure PEP 503 name normalization, PEP 440 version comparison, yanked-release filtering, models, and exceptions.                          | Standard library + `packaging`.                |
| Application      | `src/pypi_auto_publish/application/`    | `Mediator`, `PlanPublishQuery`, `PublishPackageCommand`, and abstract ports under `interfaces/`.                                        | `domain/`, `inject`, and own `application/`.   |
| Infrastructure   | `src/pypi_auto_publish/infrastructure/` | `PackageBuildService` (PEP 517 + wheel METADATA + `twine check`), `PyPIIndexService`, `TwinePublishService`, and `GitHubOutputService`. | `domain/`, `application/`, external libraries. |
| Composition Root | `src/pypi_auto_publish/di.py`           | Wires `DIContainer`, `inject` bindings, `Mediator` handler registrations, and `override_dependencies`.                                  | All inner layers and adapters.                 |
| Presentation     | `src/pypi_auto_publish/presentation/`   | Public Python facade (`plan_publish`, `publish_package`) and Typer CLI (`pypi-auto-publish`).                                           | `domain/`, `application/`, `di.py`, `typer`.   |

---

## Enforcement
AST tests in `tests/units/domain/test_architecture_boundaries.py` verify layer import boundaries, confirm zero `repositories/` or `application/services/` packages exist, confirm every `application/interfaces/` port has a concrete adapter in `infrastructure/services/`, and confirm every CQRS handler is registered in `di.register_handlers`.
