# AGENTS.md — CSQTT Core

Постоянные инструкции для Codex и других агентов разработки. Основной язык общения, документации и интерфейса — русский. Идентификаторы кода и протоколов сохранять в исходной форме.

## 1. Назначение проекта

- Продукт: **CSQTT Core**, репозиторий [Xenofan-git/CSQTT-Core](https://github.com/Xenofan-git/CSQTT-Core).
- Целевые платформы: Debian/Ubuntu Linux ARM64 (aarch64); первая аппаратная платформа — NanoPi R3S LTS, Debian 13.
- Единая веб-панель для двух независимых ядер: CSQTT Core и sing-box.
- Серверные цели Deploy по уточнению владельца: AMD64 (x86_64), ARM64 (aarch64), ARMv7 (armhf). Каталог распознаёт все три; approved payload/исполнение сейчас только ARM64. AMD64/ARMv7 остаются открытой интеграцией до принятия пакетов; не объявлять полную поддержку по одному ELF/CLI. Клиентская панель остаётся ARM64.
- Это Linux-проект, не Android-приложение. Android-исходники служат источником для выборочной адаптации.
- История upstream: [CSQTT 2.1.9](https://github.com/amurcanov/csqtt/releases/tag/v2.1.9), затем [CSQTT 2.5.0](https://github.com/amurcanov/csqtt/releases/tag/v2.5.0), конечный ориентир — [CSQTTR 2.5.3](https://github.com/Afteroid/csqttr/releases/tag/v2.5.3).
- Точный исходный коммит 2.5.3: `84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806`. Для воспроизводимой Linux-сборки применять существующие pinned upstream и selective patches, а не произвольную последнюю версию.
- Из ранней альтернативной реализации использован механизм автоматического получения VK-токена. Не возвращать старое название продукта в интерфейс. Не ломать исторические идентификаторы, лицензии и provenance ради переименования.

## 2. Как начинать каждую задачу

1. Определить фактическую ветку, HEAD, состояние рабочего дерева и актуальный remote HEAD. Не считать имя каталога доказательством ветки.
2. Прочитать этот файл, относящиеся к задаче исходники, последние записи журналов и результаты CI. Учитывать новые явные решения владельца проекта. Старые разделы README и журналов могут описывать уже исправленные дефекты.
3. Найти существующий функционал и тесты. Не выполнять повторно работу, которая уже завершена и не затронута текущим изменением.
4. Вносить минимальные целевые изменения. Не переписывать исправно работающие части, не смешивать несвязанные задачи.
5. Если задача требует внешнего доступа, а его нет, продолжать допустимую работу с доступными исходниками; явно перечислить непроверенное. Не придумывать доступ или результаты.

## 3. Архитектурные инварианты

- CSQTT Core и sing-box имеют независимые процессы, конфигурации, логи и жизненные циклы. Остановка одного ядра не должна автоматически останавливать другое.
- Весь управляемый панелью proxy-routing выполняет sing-box: собственный SOCKS5 inbound → упорядоченные правила → DIRECT, собственный SOCKS5 CSQTT или пользовательский SOCKS5 outbound.
- Рекомендуемый локальный sing-box inbound: `127.0.0.1:19180`; CSQTT SOCKS5 outbound — отдельный endpoint (в текущей спецификации `127.0.0.1:12500`). Перед изменением сверять реальные конфигурации. Не открывать неаутентифицированный публичный SOCKS5.
- DIRECT — первая закреплённая карточка: нельзя удалить или переместить; разрешены переключение и редактирование условий. Legacy Direct-списки мигрировать в одну каноническую карточку, без скрытых правил и потери явного Enabled.
- CSQTT — обязательное условное правило, независимое от включения процесса на вкладке «Подключение»; можно перемещать ниже DIRECT и переключать, нельзя удалить.
- Пользовательские правила: добавление, изменение, удаление, переключение, reorder; текущий лимит 15. First-match сверху вниз. Выключенные правила пропускаются.
- `route.final` — отдельный выход для unmatched traffic (по умолчанию direct); не скрытая безусловная карточка CSQTT.
- Категории доменов/IP: штатные sing-box Rule Sets, local/remote, JSON source/SRS binary. Не писать собственный legacy GeoSite/GeoIP parser. Не выдавать поддержку реестра за наличие полного готового каталога.
- Проверка конфигурации до атомарной активации, rollback при ошибке, сохранение действующей конфигурации и проверка ссылок перед удалением Rule Set.
- Не менять global/default routes, системный DNS, firewall, TUN auto-route/auto-redirect ради sing-box. Не затрагивать соседние службы и маршруты управления.

## 4. Веб-панель

Порядок семи вкладок: **Подключение → Туннель → Деплой → Логи → Директ → Маршрут → Sing-box**.

Сохранять утверждённые оформление, русский язык, графитово-фиолетовую тему и совместимость мобильных/настольных размеров. Не менять UI без необходимости. Карточки маршрутов с drag handles, переключателями и раскрывающимся редактором. Вкладка Sing-box показывает независимое состояние, настройки общего inbound (адрес, порт, протокол), конфигурацию и Rule Sets.

Длительные операции должны отображать фактическое состояние, этапы, результат или ошибку. Не показывать успешную установку по одному маркеру, неполному логу или завершению предварительной проверки.

## 5. DeployManager и безопасность эксплуатации

- Серверный CSQTT Core использует отдельные UDP 47000 / TCP 47002, не вмешивается в оригинальный Android CSQTT на 46000/46002.
- Существующие SHA-256 pins, проверки происхождения компонентов, изоляция, ownership/port checks и production gates сохраняются.
- Не принимать недостоверный inventory, не передавать секреты через аргументы команд, URL, логи и коммиты. Не копировать реальные ключи и пароли в тесты или документацию.
- Различать проверку окружения, локальные тесты, симуляцию, реальное развёртывание и приёмку. Не снимать защитные ограничения ради зелёного теста. Не обходить отклонённые инструментом операции альтернативным каналом или через пользователя.
- Не изменять рабочие VPS, NanoPi, Keenetic, Tailscale, HydraRoute, M-UI Fusion, Xray и другие сервисы без отдельного согласования. Перед разрешёнными эксплуатационными изменениями — план, резервная копия, критерии успеха и отката.
- До отдельной приёмки не продвигать экспериментальный пакет в production. Не публиковать релиз, не сливать в main и не менять рабочую ветку без согласования.

## 6. Карта исходников

| Файл / каталог | Назначение |
|---|---|
| `adapt/csqtt-panel-preview.html` | Веб-панель |
| `adapt/headless_main.go` | Linux Go API/контроллер |
| `adapt/singbox_config_linux.go` | Генерация конфигурации sing-box |
| `adapt/singbox_manager_linux.go`, `adapt/singbox_transaction_linux.go` | Жизненный цикл, применение и восстановление |
| `adapt/deploy_libs_core.go` | Мост контроллер → DeployManager |
| `adapt/deploy-manager-core/` | Go helper; проверки, inventory, локальные контракты |
| `server-assets/deploy-csqtt-core-250.sh` | Канонический закреплённый установщик |
| `adapt/derive-csqtt-core-deploy-250.py` | Воспроизводимая генерация установщика; кандидат отдельно |
| `adapt/derive-csqtt-core-unified-linux-253.py` | Воспроизводимая адаптация объединённых Linux-исходников |
| `adapt/test-csqtt-deploy-manager-offline.sh` | Автономная проверка менеджера |
| `adapt/test-csqtt-panel-contract.py`, `adapt/test-csqtt-panel-browser.py` | Статические и браузерные проверки панели |
| `.github/workflows/` | CI; проверять условия запуска и реальный статус |

## 7. Сборка и испытания

- Для Go DeployManager доступна автономная проверка: `bash adapt/test-csqtt-deploy-manager-offline.sh` (Linux, Go и Python; некоторые тесты требуют OpenSSH SFTP).
- Сохранять совместимость с Linux ARM64. В CI использовать версии toolchain из соответствующего workflow. Не подменять pinned компоненты случайными бинарниками.
- Перед коммитом: целевые регрессионные тесты, форматирование изменённого кода, `git diff --check`; Go race/vet и ARM64 в соответствии с затронутым компонентом.
- Для UI проверять семь вкладок и размеры 390/768/1280/1440/1920 px, API и сохранение настроек. При изменении маршрутизации проверять реальный закреплённый sing-box, а не только генерацию JSON.
- Учитывать происхождение fixture и ограничения среды. Раздельно фиксировать native ARM64, QEMU, локальные реальные протоколы, mock, skipped. Cross-compile не равен выполнению на ARM64.
- CI зелёный только после проверки результата всех нужных jobs именно на проверяемом SHA; старый зелёный run не распространяется автоматически на новый commit.
- Не запускать повторные или тяжёлые тесты без необходимости; сначала сверить реестр доказательств и доступные CPU/RAM/диск.

## 8. Подробное журналирование каждого действия — правило владельца от 2026-11-26

По прямому указанию владельца каждое действие по CSQTT Core конспектировать
подробно и в дальнейшем продолжать это во всех перечисленных местах:

1. **Амстердамский VPS:** /srv/projects/CSQTT-Core/journals/ —
   CSQTT-sing-box-PROJECT-SUMMARY.md и
   CSQTT-sing-box-for-Debian-Ubuntu-ARM64-JOURNAL.md.
2. **NanoPi R3S LTS:** /home/pi/chatgpt/CSQTT-sing-box-for-Debian-Ubuntu-ARM64/ —
   те же два имени файлов. Сначала проверять hostname и модель устройства;
   не путать NanoPi R3S с NanoPi R5C.
3. **Рабочий репозиторий Xenofan-git/CSQTT-Core:** этот AGENTS.md в корне
   актуальной рабочей ветки. Здесь хранить постоянные инструкции, подробный
   конспект действий, решений, ошибок, проверок и текущего состояния проекта.

Это указание заменяет прежнее ограничение «AGENTS.md только для краткого
checkpoint». Подробные действия нельзя оставлять исключительно в чате или
во внешнем отчёте: их конспект должен попасть также в этот файл.

Для каждого действия записывать: дату/время и идентификатор этапа; запрос/цель;
какой узел, ветка, исходный SHA и файл затронуты; команду или точное описание
операции без секретов; результат/ошибку; сделанные изменения; проверку и её
границы; новый SHA и CI при наличии; следующий шаг. Фиксировать и чтение,
проверку доступа, отсутствие изменений, отказ инструмента, неудачный запуск
и исправление. Не подменять неизвестное предположением или старым результатом.
Связанные короткие операции можно описывать одним последовательным пунктом,
сохраняя действие и результат каждой. Не создавать бесконечные записи о
самом журналировании: операция записи/сверки отмечается итогом своего этапа.

После каждого действия или короткой связанной группы дополнять конспект;
перед ответом пользователю завершать записи этапа во всех трёх местах.
После записи читать файл обратно; для точной копии сверять SHA-256.
Не затирать локальную историю NanoPi историей другого узла: дополнять
недостающими записями, перед объёмным переносом сохранять резервную копию.
Точные копии Амстердама хранить отдельно на NanoPi в amsterdam-master/:
CSQTT-AMS-MASTER-SUMMARY-LATEST.md и CSQTT-AMS-MASTER-JOURNAL-LATEST.md.

При недоступности места назначения записывать это в доступные журналы и
AGENTS.md, перечислять недоставленные записи и при восстановлении доступа
досинхронизировать их. Не объявлять запись выполненной без readback.
В AGENTS.md сохранять подробный проверенный конспект с идентификаторами
исходных записей; не копировать секреты или выдавать старую запись за новую.
Документационные изменения публиковать в текущую ветку; не повторять уже
пройденные тесты приложения/локального SSH/SFTP из-за правки журналов.

## 9. Checkpoint для начала работы — 2026-11-26

Это историческая точка передачи, не требование откатывать более новые коммиты.

- Подтверждённая владельцем ветка: `test/csqtt-deploy-authenticated-sftp-20261126`.
- Базовый проверенный SHA перед добавлением AGENTS.md: `ff7f5982be1da3b47713a66ff2bfb41815d13403`.
- CI Deploy: [45796135833](https://github.com/Xenofan-git/CSQTT-Core/actions/runs/45796135833) — SUCCESS на AMD64 и ARM64; opt-in SSH fixture и внешние доказательства исключены из автономного CI.
- На Московском VPS: 20/20 групп Go race, 4/4 новых ARM64 QEMU сценария аутентифицированного локального SFTP. Проверка host/client key, порчи файла и целостности успешной передачи. Это отдельные одноразовые stdio-сеансы SSH с тестовыми ключами, без удалённого TCP-подключения и без запуска установщика.
- На более раннем SHA `c88e9ec` подтверждены CI: [браузер](https://github.com/Xenofan-git/CSQTT-Core/actions/runs/45467844175), [ARM64 apply/rollback](https://github.com/Xenofan-git/CSQTT-Core/actions/runs/45467844126), [SIGKILL recovery](https://github.com/Xenofan-git/CSQTT-Core/actions/runs/45467844077). Не считать их автоматически доказательством новой сборки.
- DeployManager в текущем runtime **inventory-only**; после успешной инвентаризации возвращает `ErrIsolationRequired` / exit 73. Проверка API→controller→helper выполнялась с synthetic SSH. Полный удалённый lifecycle не реализован и не принят.
- Предыдущая прямая лабораторная установка и проверка rollback не доказывают работу полного пути из веб-панели. Реальный авторизованный VK/TURN full-chain также не принят.
- Следующие задачи согласовывать по актуальному состоянию: полноценный Deploy и отдельная изолированная приёмка, затем VK/TURN и окончательная Linux ARM64 приёмка. Не заявлять завершение по симуляциям; уважать ограничения доступного окружения.
- Отчёты: `adapt/CSQTT-DEPLOY-INTEGRATION-REVIEW-2026-11-26.md`, `adapt/CSQTT-DEPLOY-REQUEST-CONTRACT-2026-11-26.md`, `adapt/CSQTT-DEPLOY-EVIDENCE-2026-11-25.md`, `adapt/CSQTT-DEPLOY-MANAGER-LAB-TEST-2026-11-25.md`.

### Источник модели и кода Deploy — уточнение владельца 2026-11-26

Модель и код Deploy брать из оригинального Afteroid/csqttr v2.5.3,
commit 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806:
ServerCheck.kt, DeployOperations.kt (DeploySSHClient.upload/execResult,
performServerCheck/performDeploy/performUninstall), SshTransportConnection.kt,
ServerCoreCache.kt. Адаптировать эту последовательность и семантику к Go/Linux
ARM64 и отдельному namespace CSQTT Core; для каждого существенного переноса
указывать исходную функцию и причины отличий. Это уточняет реализацию раздела 5.

Оригинал использует готовый SSHJ SSH/SFTP backend. Собственный SFTP wire-клиент,
добавленный в b29c8c9, является нашей экспериментальной реализацией транспорта,
а не кодом оригинального Deploy. Его сетевые тесты не подтверждают перенос
performDeploy/performUninstall. При продолжении сверять и приводить реализацию
к исходной модели; не развивать отдельную заменяющую модель установки.
Платформенные отличия, существующие pins, проверка целостности/владения,
сохранение update-конфигурации и ограничения production сохраняются.

## 10. Подробный конспект проекта и действий текущей сессии — 2026-11-26

### 10.1. Принятые решения и фактическая точка продолжения

- Владелец подтвердил репозиторий Xenofan-git/CSQTT-Core и рабочую ветку
  test/csqtt-deploy-authenticated-sftp-20261126. Разработка/сборка ведутся на
  Московском VPS; журналы — на Амстердаме и NanoPi R3S LTS. Имя каталога
  не определяет текущую ветку: каталог csqtt-core-linux-unified-253-20261122
  при проверке фактически содержал branch test/csqtt-core-deploy-manager-lab-20261125,
  HEAD34adbcd, поэтому его не использовали как актуальный исходник.
- Активное дерево:
  /srv/development/isolated-checkouts/csqtt-deploy-authenticated-sftp-20261126.
  Начальная сверка дала ff7f5982be1da3b47713a66ff2bfb41815d13403.
  Перед текущей документационной задачей local/remote совпали:
  b59ae0d69b474a79ebc32958ef777970bf19ceab; дерево чистое.
- Цель проекта и все архитектурные/UI-инварианты описаны в разделах1–5:
  Linux ARM64, независимые CSQTT/Sing-box, маршрутизация только Sing-box,
  семь вкладок, Rule Sets и разделённые порты. Рабочий интерфейс исторически
  базировался на CSQTT2.5.0; конечный upstream для модели/кода — Afteroid
  CSQTTR2.5.3, точный commit84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806.
- Пропуск «Директ» в первом перечислении пользователя сверили с журналами
  и кодом: пятая вкладка «Директ», шестая «Маршрут», седьмая Sing-box.
  Новой перестройки интерфейса не делали.

### 10.2. Восстановление контекста и аудит

1. Прочитана локальная SSH-конфигурация для поиска существующего доступа.
   Подключение к Амстердаму подтвердило hostname ams-1-vm-skeg.
   Каталог /srv/projects/CSQTT-Core содержит journals/staging/backups;
   это не рабочее Git-дерево. В локальной рабочей папке исходников не было.
2. Изучены архитектура, индексы и актуальные/относящиеся к задаче записи
   обоих журналов. Старый CONTEXT.md содержит устаревшие snapshots, поэтому
   факты сверялись с поздними датированными записями и кодом. Полный
   построчный аудит всей многомегабайтной истории не заявлялся.
3. GitHub connector использован для чтения веток, исходников, Actions и jobs.
   Приватный ключ доступа к GitHub не извлекался и в документацию не помещался.
   SSH к Московскому VPS подтвердил msk-1-vm-vw4n и чистую актуальную ветку.
4. В коде проверены закреплённый system-direct, независимый system-csqtt,
   порядок правил, реестр Rule Sets, общий inbound и разделение портов.
   Исправление legacy DIRECT Enabled уже присутствует; нового исправления
   маршрутизации в этой сессии не вносили.
5. CI45796135833 на ff7f598: SUCCESS на AMD64/ARM64; предыдущие
   45795740473 и45795194018 также SUCCESS. Это offline/fixture acceptance.
   На c88e9ec подтверждены browser45467844175, ARM64 apply/rollback45467844126
   и SIGKILL recovery45467844077. Старые статусы не распространялись на новый код.
6. Установлено основное незавершённое место: shipped manager выполняет
   inventory и возвращает ErrIsolationRequired/exit73. Ранее ручная установка
   в ARM64 guest и отдельный rollback не доказывают полный путь
   панель→контроллер→manager→SSH install/update/uninstall.
   Реальный авторизованный VK/TURN full-chain также не принят.
7. Результаты и подтверждение рабочей ветки внесены в оба журнала Амстердама
   с readback. В этот момент NanoPi-журналы ещё не были обновлены; пробел
   устранён при синхронизации, описанной в10.6.

### 10.3. Подключение реального транспорта — b29c8c9

Запрос: подключить удалённый транспорт, не повторяя уже пройденные локальные
SSH/SFTP-проверки.

1. Прочитаны main.go, staging_contract.go, lifecycle_contract.go, тесты,
   offline runner и отчёты Deploy. Найдено: SFTP peer существовал только
   в тестах, действующий helper останавливался после inventory.
2. Для редактирования получена рабочая копия Go-файлов в локальное workspace;
   изменения отправлялись обратно в актуальное дерево Московского VPS.
   Сборка выполнялась на VPS Go1.27.3, не подменяла production-пакет.
3. Добавлен remote_transport.go: OpenSSH для аутентификации и выполнения
   inventory, собственный ограниченный SFTPv3 wire-client для subsystem
   channel; строгий known_hosts, собственный временный askpass,
   ключ по существующему пути, отсутствие секретов в argv/сыром выводе.
4. main.go получил verifiedAssets: проверка размера/SHA/ARM64 ELF и передача
   тех же snapshot bytes, без повторного открытия проверенного pathname.
   Существующая inventory использует общий remoteTransport.
5. Новый режим --stage-only --assets PATH:
   validate→pinned assets→inventory→private remote directory→SFTP put→
   bounded readback size/SHA→rename→cleanup. Каталог0700, файлы0600,
   эксклюзивное создание. Маркер CSQTT_STAGE_VERIFIED_AND_CLEANED.
   Установщик не запускается, install-success не сообщается.
6. При неопределённом результате передача/rename не повторяются.
   Cleanup может переподключиться только для удаления известных файлов
   собственного каталога; рекурсивное удаление не применяется.
   Неполная очистка возвращает ошибку с путём каталога.
7. Добавлены remote_transport_test.go; staging_contract.go уточнён для
   рабочего peer; offline runner исключает opt-in network env/tests;
   существующий отчёт CSQTT-DEPLOY-INTEGRATION-REVIEW-2026-11-26.md дополнен.
8. Инструмент редактирования сообщил ошибку исполнения sandbox на одном
   вызове; разрешённые файлы локального workspace изменены через Python.
   Попытка обычного SSH Moscow→Amsterdam остановилась на неизвестном host key:
   known_hosts и доверие не менялись. Для inert network acceptance использован
   уже проверенный доступ Termux→Moscow, а не заблокированная установка в guest.
9. Новые протокольные проверки и отказ staging до подключения прошли -race.
   После изменения чтения assets прошли существующие pinned verification
   и snapshot regressions. Итого четыре top-level группы PASS; go vet PASS.
   Набор прежних local SFTP/stdio SSH fixtures не повторяли.
10. На Moscow собраны ARM64 test executable и ARM64 manager. Test executable
    запущен на физическом ARM64 Termux-клиенте, SSH endpoint — Moscow VPS:
    TestRemoteTransportRealEndpoint PASS24.93s, 266240 bytes inert text,
    final readback после rename, отсутствие part/directory; затем два inert
    объекта через общую функцию staging. Это реальная сеть, не local stdio.
11. TestRemoteTransportLostSessionCleanup PASS6.38s: отменён только дочерний
    SSH-процесс теста; новый канал использован для cleanup; отдельная сессия
    подтвердила отсутствие каталога. Независимый find /tmp подтвердил очистку.
12. ARM64 manager:
    /tmp/csqtt-deploy-remote-transport-arm64,
    SHA2564fbf25bcc35126e87e64ac84d0c971a8311758ccc529e59f5cecb6cdcf837854.
    Это собранный экспериментальный файл; controller pin и установленный
    NanoPi binary не изменялись. CLI с реальными executable release payload
    не запускался; проверки использовали inert text.
13. Проверены форматирование, go vet, diff --check, bash -n runner.
    Код опубликован b29c8c9e9add41cc52ba6e8de758bbdf83792537.
    Непосредственный parent b0be4c7 — отдельный docs-коммит с AGENTS.md,
    появившийся во время работы; сохранён и прочитан после обнаружения.
    Начальная точка аудита была ff7f598. Уточнение отчёта — f4a8070dcef5f9d2420772a7d19bdb0f14c0009e.
14. Оба коммита с [skip ci], чтобы не повторять локальные проверки.
    Свежий полный CI не заявлялся. Runtime/services/routes/DNS/firewall,
    installer gates, main, release и устройства не менялись.

### 10.4. Исправление направления по оригиналу2.5.3 — b59ae0d

- Пользователь уточнил: брать модель и код оригинального CSQTTR2.5.3.
  Проверен tag через GitHub API:84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806.
- Прочитаны на immutable SHA:
  DeployOperations.kt, SshTransportConnection.kt и ServerCheck.kt.
  Первичные функции: uploadInternal, execResult, performServerCheck,
  performDeploy, performUninstall, planDeploy.
- Оригинал использует готовый SSHJ backend: SFTP put/lstat, далее предусмотренные
  SCP/stream fallback и ограниченные повторы; performDeploy определяет
  архитектуру, готовит assets, передаёт установщик/сервер и при Install env/
  overrides. Update сохраняет конфигурацию. execResult возвращает вывод/exit;
  успех проверяется по exit0 и соответствующему маркеру.
- Признано различие: наш wire-client — самостоятельный транспортный прототип.
  Он пока не заменён и не считается переносом полного Deploy2.5.3.
  Дальнейший код должен следовать исходным функциям и модели с явными
  платформенными отличиями, а не создавать другую последовательность установки.
- Правило внесено в AGENTS.md и существующий integration report;
  commit b59ae0d69b474a79ebc32958ef777970bf19ceab опубликован, дерево чистое.
  Документация проверена diff --check; тесты/CI/runtime не менялись.
  Оба журнала Амстердама дополнены и прочитаны обратно.

### 10.5. Предшествующие доказательства: не перепроверять без изменений

Эти сведения перенесены из датированных журналов и не являются новыми
испытаниями текущей сессии:

| Этап | Результат и граница доказательства |
|---|---|
| DIRECT legacy toggle, 4b473b1 | Явный Enabled карточки сохраняется при legacy lists; 111 Go top-level PASS, один fwmark VM SKIP, шесть route paths и браузерные сценарии PASS. |
| Rule Sets, 89830a0 | Реальный pinned Sing-box ARM64 через QEMU:12 TCP paths с JSON/SRS, приоритет/выключение/DIRECT; HTTPS source и cache после отключения источника PASS. Remote binary download и timed refresh не объявлены проверенными. |
| Deploy asset integrity, 57c0a68 | O_NOFOLLOW/nonblocking, точный размер/SHA тех же bytes, проверка ARM64 ELF; candidate helper не подменял production pin. |
| Update preservation, 6c451cb/049e942 | Сохранение env/overrides и ограниченный parser environment; локальная логика ещё не подключена к remote update. |
| Lifecycle contract, d922a16 | check→stage→execute once→postcheck, маркеры/exit/отмена; in-memory simulation, не удалённая установка. |
| API/process review, 42dea19 | Локальный ARM64 controller→manager с synthetic SSH и inventory; не полный install. |
| Local SFTP, c5efe5d | Реальный local SFTP subsystem для inert data, повреждения/очистка; без удалённого SSH. |
| Authenticated local SFTP, ff7f598 | Одноразовый sshd stdio с временными ключами; host/client key/целостность; без сетевого install. |
| UI24 ноября, c88e9ec и предшественники | Изменения вкладок, формы, темы, updater и Deploy status/progress описаны в62 восстановленных записях; старые success привязаны к своим SHA. |
| ARM64 guest install/rollback25 ноября | Отдельная прямая установка и восстановление наблюдались; это не доказательство вызова из нового manager/панели; ограничения и недостающие exit assertions сохраняются в журнале. |

### 10.6. CSQTT_CORE_TRIPLE_DETAILED_JOURNAL_POLICY_20261126

Запрос владельца: конспектировать каждое действие в журналы VPS и NanoPi R3S,
а также подробно вести все сведения проекта в корневом AGENTS.md.

1. Проверены branch/HEAD/clean state и remote HEAD на Moscow:
   b59ae0d, совпадение local/remote, без чужих незакоммиченных изменений.
2. Прочитаны текущий раздел8 AGENTS.md и прежняя политика двойного
   журналирования CSQTT_NANOPI_DOUBLE_JOURNAL_POLICY_20261121_1007Z.
   Новый запрос владельца заменяет ограничение кратким checkpoint.
3. SSH через существующий nanopi-vps подтвердил hostname NanoPi-R3S-LTS и
   /proc/device-tree/model:FriendlyElec NanoPi R3S LTS. Tailnet read-only
   подтвердил доступность R3S; отдельный R5C не использовался.
4. Проверены родительские AGENTS-файлы целевого каталога и оба NanoPi-журнала.
   Последние локальные записи были от23 ноября. amsterdam-master существовал.
5. Оба актуальных журнала Амстердама прочитаны в рабочую папку journal-sync;
   выделены62 отсутствующих раздела24–26 ноября из каждого файла.
   Копии переданы на NanoPi в .journal-sync-20261126-full-recording.
6. Для каждого NanoPi-журнала сохранён backup
   .bak-before-full-recording-20261126. Недостающие62 раздела добавлены
   с пометкой исторического переноса; проверено сохранение прежнего префикса
   bytes и наличие каждого перенесённого блока. Runtime/службы не менялись.
7. amsterdam-master обновлён точными copies с backup предыдущих LATEST.
   Проверено равенство bytes/SHA256:
   SUMMARY698afd060cef4969d6976fbb696428181beb8f67b7bb3d8381b92d49d4cac2ae;
   JOURNAL2447a3c7b8e739422cba94f3232dcf7ffa50238ad6ec92fea8ee23ddb256a342.
   Это хеши snapshot ДО итоговой записи текущего этапа; после неё mirror
   обновляется снова. Не сравнивать старый hash с дополненным файлом.
8. Раздел8 AGENTS.md заменён новой постоянной политикой; раздел10 содержит
   подробный конспект выполненных действий, проверок, ошибок и источников.
   Исторический раздел9 оставлен с датой, а не выдаётся за текущий HEAD.
9. Итог этапа и SHA документационного коммита фиксируются одноимённой записью
   в журналах обоих узлов. Сам SHA коммита AGENTS.md определяется Git history,
   чтобы избежать циклического вписывания собственного ещё не созданного SHA.
   После итоговой записи требуется readback всех четырёх journals и exact
   mirror SHA; фактическое завершение указывать только после этих операций.
10. Для этой задачи изменяется только документация. Новая сборка, тесты
    приложения, локальный SSH/SFTP suite и CI не нужны и не запускаются.

### 10.7. Что ещё не завершено

- Приведение транспорта/Deploy к исходной модели и коду CSQTTR2.5.3.
- Реальные exec установщика, install/update/uninstall, результат/exit,
  независимый postcheck и интеграция с controller/UI. Stage-only это не заменяет.
- Отдельная проверка полного авторизованного VK/TURN.
- Подтверждённая приёмка прежде изменения production pins/пакетов.
- Каждое следующее действие и его результат добавлять в этот файл и обе пары
  журналов по разделу8; доступность одного узла не подразумевает запись на другом.

### 10.8. CSQTT_CORE_UPSTREAM_DEPLOY_PREPARE_20261126

- Владелец: повторять модель и код оригинального CSQTTR 2.5.3 настолько,
  насколько позволяют Linux ARM64 и существующие ограничения изоляции.
  Начальный HEAD d1bed6392be154e4b41d87f5c884c5d23e68c92d; локальная
  и удалённая ветка test/csqtt-deploy-authenticated-sftp-20261126 совпали.
- Прочитаны оригинальные DeployOperations.kt: performDeploy,
  performUninstall, serverArchitectureForMachine, systemdEnvironmentValue,
  а также наш transport, update_config и pinned installer. Один read-only
  запрос завершился ошибкой кавычки shell; исправленный запрос прошёл.
- Оригинал проверяет uname -m перед выбором серверного ELF. Добавлен
  requireRemoteARM64: read-only проверка по текущему OpenSSH-транспорту
  с лимитом 10 секунд перед inventory и передачей в stage-only.
  Принимаются только aarch64/arm64; AMD64 и ARMv7 отклоняются, поскольку
  в нашей сборке закреплён только ARM64 ELF. Не подменять pinned assets.
- Новый upstream_prepare.go переносит systemdEnvironmentValue оригинала
  и локальную подготовку WEB env / main_password JSON по режиму:
  Install создаёт настройки; Update сохраняет проверенный existing env,
  overrides и DB (текущий pinned installer требует эти файлы, в отличие
  от оригинала); Uninstall не формирует секреты. Reinstall не принят.
  Это локальная логика, пока не подключённая к удалённому lifecycle.
- Тесты upstream_prepare_test.go: четыре новые группы PASS на Moscow
  Go1.27.3 race и ARM64 QEMU; go vet PASS. SSH architecture test использует
  synthetic executable, не сетевой SSH. Реальная передача/установка не
  запускалась. Старые тесты не повторялись. Offline runner требует новые
  группы; bash -n PASS, git diff --check PASS.
- Изменены main.go, remote_transport.go, upstream_prepare.go и его тест,
  offline runner и AGENTS.md. Без изменения production pins, установщика,
  controller/UI, сети и служб. Следующее: проверить соответствие остальных
  операций оригиналу и отдельно принять удалённый lifecycle в разрешённой
  среде. Не выдавать подготовку конфигурации за установку.

### 10.9. CSQTT_CORE_UPSTREAM_EXEC_RESULT_20261126

- Запрос владельца: продолжить адаптацию оригинального CSQTTR 2.5.3.
  Проверены clean local/remote HEAD cbb271926813d63a1ce9784280b19c2dec10166a,
  upstream 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806 и текущие исходники.
  Сопоставлены DeploySSHClient.execResult, критерии exit/markers и
  последовательность performUninstall.
- Новый upstream_exec_result.go адаптирует границу результата SSH для
  существующих read-only операций uname -m и bash -s inventory.
  Раздельные stdout/stderr, подтверждённый код завершения, неизвестный
  результат при SSH exit255, сигнале, таймауте или превышении лимита.
  Не принимает произвольную команду и не запускает установщик.
  requireRemoteARM64 и inventory используют этот общий механизм.
- Исправлена тестовая модель performUninstall: перед execute необходим
  этап передачи скрипта, как в оригинале, без бинарника и новых паролей.
  Добавлен сценарий отказа передачи скрипта удаления. Модель всё ещё
  in-memory, реальное удаление не подключено.
- Первичная компиляция обнаружила лишний import bytes, удалён.
  Новый overflow-тест затем выявил настоящий дефект: embedded bytes.Buffer
  продвигал ReadFrom, из-за чего os/exec io.Copy мог обходить bounded Write.
  Буфер сделан закрытым полем с явными Len/String/Write; превышение 64 KiB
  на каждый поток теперь отклоняется. Новые тесты покрывают exit0/20/255,
  overflow, timeout, запрет неизвестного действия, отмену и недопустимость
  использования stderr как доказательства inventory.
- После исправления 8 затронутых групп Go race PASS на Moscow и 8 групп
  ARM64 QEMU PASS; go vet, bash -n runner и git diff --check PASS.
  Логи /tmp/csqtt-upstream-exec-20261126-{race,arm64}.log.
  Новые группы включены в required offline CI. Остальные тесты и сетевые
  испытания не повторялись. Полный CI не запускался.
- Production pins, installer, UI, сеть и рабочие службы не менялись.
  Подтверждена адаптация read-only результата, а не полного execResult
  с real-time progress/remote mutation. Реальный install/update/uninstall
  и независимая lifecycle-приёмка остаются незавершёнными.

### 10.10. CSQTT_CORE_UPSTREAM_CHECK_FIRST_COMPLETE_20261126

- Запрос владельца: продолжать адаптацию CSQTTR 2.5.3. Проверены
  local/remote HEAD 4d0a49681499892dc6cab82188cfd7ff8682b092,
  upstream 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806.
  Изучены ServerCheck.kt, performServerCheck, controller, UI, тесты.
- Выявлено расхождение: deployProgressSnapshot мог выставлять preflight
  при одном end и текстовом признаке завершения, даже если
  deployInventorySummary отклонял неполный или противоречивый отчёт.
  Новые regression assertions сначала FAIL на неизменённом controller.
- В adapt/headless_main.go статус preflight требует одновременно полного
  валидного inventory, единственного end, точного terminal notice и
  единственного isolation marker, без конфликтующих install/uninstall/
  success markers. Неоднозначные данные дают unknown, а ошибки — error.
  Inventory выдаётся только вместе с подтверждённым preflight.
  Production helper pin, installer, controller deployment permissions
  и UI не изменялись.
- В adapt/deploy_progress_linux_test.go добавлены проверки пропуска каждого
  обязательного поля, дублей, неизвестных записей, конфликтующих markers,
  подстрок вместо точных сообщений и формата действующего helper.
- Targeted controller tests 3/3 AMD64 и 3/3 ARM64 QEMU PASS, go vet PASS.
  Actual pinned ARM64 process contract 2.13s PASS на отдельном scratch
  controller, неизменённый helper SHA277e98735d6cb87222c9a908a47c193a8917d6535dd5c6958c9aba681356c731,
  synthetic SSH and credentials; никакого сетевого Deploy.
  Логи /tmp/csqtt-check-first-20261126-{red,green,arm64,process}.log.
  Полный CI, прочие тесты и сетевые SSH/SFTP проверки не повторялись.
- Это устранение дефекта реального API предварительной проверки по модели
  upstream, не реализация запуска установщика. Install/update/uninstall
  через удалённый transport и приёмка всё ещё отсутствуют. Рабочие
  службы, устройства и production configuration не изменялись.


### 10.11. 2026-11-26 — продолжение полной адаптации DeployManager (этап в работе)

- Проверены clean local/remote HEAD f85fb8bdc301476fb83b83badd39a10080e23d12 и рабочая ветка test/csqtt-deploy-authenticated-sftp-20261126 на Московском VPS. Прочитаны AGENTS.md, последние записи обоих журналов Амстердама, manager/controller/UI, pinned installer и существующий uninstall candidate.
- Сверена локальная копия оригинала Afteroid/csqttr: HEAD 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806. В запросе пользователя путь DeployManager.kt неточен: настоящий файл расположен app/src/main/java/com/csqtt/client/DeployManager.kt (без ui/legacy). GitHub fetch указанного пути вернул404; прочитан правильный файл из pinned checkout, а также DeployOperations.kt, SshTransportConnection.kt, ServerCheck.kt и deploy.sh. Это не отсутствие доступа к исходникам.
- Выявлены незавершённые части: lifecycle_contract.go остаётся симуляцией; controller принимает только старый inventory helper; installer не имеет update; uninstall confirmation существует лишь в отдельном воспроизводимом candidate. Существующие защитные gates и pins сохраняются. Production/NanoPi не изменяются.
- Первый перенос: общий execResult с раздельными ограниченными stdout/stderr и потоковым callback, подтверждённым exit status, без повторного запуска команд при обрыве. Существующие read-only операции используют этот же исполнитель. Сам по себе перенос не запускает установщик и не подтверждает приёмку lifecycle. Проверки и последующие изменения записываются далее.

- Подготовлен отдельный генератор lifecycle candidate поверх прежнего pinned uninstall candidate: update по 2.5.3 сохраняет существующие настройки на сервере, приватный SFTP workspace заменяет общие /tmp uploads, mutex flock сериализует операции. Канонический установщик не изменён. Добавлен targeted test фактической потоковой доставки execResult до завершения процесса. Live install не выполнялся.

- Добавлен реальный --isolated-lifecycle: connect/architecture, pinned assets, проверка target+machine-id+Debian/Ubuntu+QEMU/KVM, SQLite integrity и hashes настроек, SFTP, однократный exec install/update/uninstall, независимый postcheck, cleanup и только затем success marker. API не может задавать lab gate: endpoint/machine-id читаются из окружения оператора. Update не передаёт новые пароли. После неизвестного исхода команды workspace сохраняется до сверки; автоматического повторного запуска нет. Production mode по умолчанию остаётся inventory. Код пока не прошёл компиляцию/испытания.

- Интегрирован bridge контроллера: отдельный candidate digest (пока закрытый placeholder), lab-only capability, Action update/uninstall, timeout и освобождение busy. В controller enrichment обновление не получает новые пароли формы. Статус успеха требует точного terminal notice и единственного маркера операции. Добавлены целевые проверки scope, сохранности, неизвестного исхода и реального exec с synthetic SSH; это не live установка.

- В существующую вкладку Deploy добавлен выбор установки/обновления; сохранены семь вкладок, оформление и существующие модальные окна. Обновление использует только SSH-данные, новые прикладные пароли не запрашиваются. Удаление показывает тот же фактический прогресс. Подготовлен отдельный сборщик лабораторного пакета без запуска/развёртывания. Первые targeted Go race проверки execResult/JSON/SFTP protocol прошли (1.799s).

- 2026-11-27: пользователь подтвердил «Доделай задания». Первая ARM64-сборка готова: SHA256 ced2f35b00ebd5170de701c0f2681fa45fb33adafb2c91dae988f6d6835eaae2. Предыдущий PTY после нового сообщения недоступен; наличие artifact подтверждает прохождение последовательной команды tests/vet/build, но подробный вывод не сохранён. Для итогового отчёта дальнейшие проверки сохраняются в файлы. Исправлена совместимость Action с прежним inventory helper: поле исключается только для старого read-only протокола. Новый digest разрешён исключительно вместе с явной lab scope. Добавлены тесты этого контракта и отсутствия новых прикладных паролей при update. Проверен доступ к NanoPi-R3S-LTS и модель FriendlyElec NanoPi R3S LTS; записи f85fb8b в журналах уже присутствуют. Системный python3 без Playwright; найден ранее установленный /srv/development/csqtt-ui-venv, установки зависимостей не требуются. Один JS orchestration вызов отклонён синтаксисом до исполнения; исправлены кавычки, повтор записал изменения.

- Итоговый targeted прогон: manager race/vet/ARM64 QEMU и controller race/vet/ARM64 QEMU PASS; JavaScript syntax и diff check PASS. Логи /tmp/csqtt-lifecycle-validation-20261127-jev84eq6. Static panel contract обнаружил устаревшую проверку соседних скобок после нового conditional update; обновлён контракт с сохранением проверки обязательных install credentials. Browser не стартовал из-за ожидания отсутствующего Chromium1254; ранее установлен Chromium1194, следующий запуск использует его явный путь без установки пакетов. При review закрыт пропуск symlink в исключённых из hash файлах SQLite/overrides; это изменяет helper и требует нового SHA. Нормализация action сохраняет отклонение дублирующихся JSON-полей. Добавлен функциональный тест prepare_uploaded_release: копирование прежних паролей, сохранение SQLite и отказ при symlink/отсутствующей базе, без установки службы.

- Новый helper после усиления path checks: SHA256 03d312495b9382d1c61966ae14276d947b346d83e8514a62671546ccd3ff4bc1; пакет /tmp/csqtt-deploy-lifecycle-20261127-candidate-2. Candidate installer SHA256 3ef1b3977d289e4bd878fe9ad87395abf30345c9b54c784bf69876ed33c43529,134626 bytes. Три функциональные проверки candidate preparation PASS (включая закрытый mutation gate для update); исправленный static panel contract PASS. Сквозная проверка actual ARM64 manager + локальный SFTP subsystem, с simulated SSH commands, прошла5/5: install/update/uninstall, preservation failure, verified rollback; журнал /tmp/csqtt-lifecycle-process-20261127.log. Installer main ни разу не исполнялся с открытым gate. Browser дошёл до update и завершил операцию через fixture, затем упал из-за чтения строкового post_data как dict в новом тесте; тест исправлен json.loads. Проверены GitHub Actions: последний run45796135833 SUCCESS относится только к ff7f598; новых CI пока нет. Проверен существующий QEMU lab: active, единственный SSH endpoint127.0.0.1:22239. Текущий validTarget намеренно не допускает loopback; исключение и сетевой доступ к guest не создавались, ранее отклонённые live действия не обходились. Полная реальная lifecycle-приёмка остаётся открытой.

- Финальные результаты: Chromium UI PASS для390/768/1280/1440/1920, включая новый update без прикладных паролей. Direct manager process fixture5/5 PASS; затем authenticated HTTP API→controller→pinned ARM64 helper→реальный stdio SFTP с simulated SSH commands5/5 PASS. Последняя ARM64 test-сборка контроллера включает новый helper pin и панель. Bridge -race после normalization fix5/5 PASS; первый запуск вне Go-модуля завершился ошибкой окружения, исправлен cwd и повторён только затронутый набор. Python syntax PASS. Основной прогон: manager17/17 native-race и17/17 ARM64 QEMU; controller+bridge9/9 native-race, controller4/4 ARM64 QEMU; vet PASS. Все ограничения live acceptance сохранены. Подробный итог и полный перечень файлов записаны в adapt/CSQTT-DEPLOY-LIFECYCLE-2026-11-27.md. Текущий конспект уже внесён в четыре удалённых журнала с readback SHA1e8c8c2cbefc8dd45e163a01cacf1dca2bd3cc78fac2447f998f112bbbf7e57e; итоговые результаты и SHA коммитов будут дописаны отдельно. У пользователя асинхронно запрошен допустимый isolated ARM64 endpoint; известный loopback стенд не допускается текущими guards.

- 2026-11-27, LAB-ENDPOINT-AUDIT: получен ответ владельца — использовать отдельный изолированный Debian ARM64 QEMU-стенд на Moscow, проверить собственный доступный IP/SSH без отключения guards; если среду организовать невозможно, завершить доступную разработку/испытания и опубликовать ветку. Повторно прочитаны постоянные инструкции AGENTS.md, отчёт этапа, service metadata, состояние ветки и remote HEAD: оба f85fb8bdc301476fb83b83badd39a10080e23d12, ветка test/csqtt-deploy-authenticated-sftp-20261126. Read-only проверки ip -j address, ip route, free -m, capability metadata, QEMU-файлов и tailscale status показали только собственные host IP200.165.226.52/100.71.202.95, около1374MiB доступной RAM, отсутствие отдельного lab peer. Через существующий ключ и strict known-host SSH прочитано состояние csqtt-deploy-lab: Debian13.8/aarch64/QEMU; eth0=10.0.2.15, hostfwd127.0.0.1:22239→22; tailscale/tailscaled отсутствуют; python3/sshd/flock/curl есть, standalone sqlite3 отсутствует; root authorized_keys есть, PermitRootLogin without-password. Прежняя csqtt-core.service активна, UDP47000/TCP47002 заняты ею, csqtt-core0 существует. Это не новый Deploy и не чистый baseline. Дополнительный маршрутизируемый IP и авторизация регистрации отдельного tailnet guest недоступны; endpoint, удовлетворяющий текущим guards, в имеющейся конфигурации не организован. Guard исключения, подмена адреса, новые forwarding/firewall/маршруты, установка/удаление службы и изменение диска guest не выполнялись. Точные требования к отдельной VM, адресу/SSH/identity, чистому snapshot, проверке update/SQLite и откату добавлены в adapt/CSQTT-DEPLOY-LIFECYCLE-2026-11-27.md. Применяется разрешённый владельцем запасной вариант публикации кода с открытой live acceptance. Проверка исторических записей об отказах не выявила нового отказа инструмента на этом этапе; ранее отклонённые операции не повторялись альтернативным каналом.

- 2026-11-27, PRE-COMMIT: итоговое дерево содержит22 целевых файла. Перечитаны runtime lifecycle и сохранённые logs: manager17/17 race и17/17 ARM64 QEMU, controller/bridge9/9 race (финальный bridge5/5), controller4/4 ARM64, два process fixture набора по5/5, candidate3/3 и Chromium5 размеров PASS. Это чтение доказательств, повторных запусков не было. git diff --check PASS; SHA lifecycle installer3ef1b397... и helper03d312495... сверены с собранным пакетом. Ошибочно предположенное имя DeployManager не существует; фактический helper определён по содержимому пакета и SHA, отсутствие файла с таким именем не является ошибкой сборки. Публикация только рабочей ветки, без main/release/production. Коммит помечен [skip ci]: выполнены адресные VPS-проверки, старые SSH/SFTP испытания и широкие CI заново не запускаются; новый GitHub CI не заявляется.

- 2026-11-27, IMPLEMENTATION-PUBLISHED: commit838141fbd7c2441f09aa87d5880c828fffe61902 создан из22 целевых файлов (1691 insertions/158 deletions); git diff --cached --check PASS, фактический файл deploy-manager имеет ожидаемый SHA03d312495b9382d1c61966ae14276d947b346d83e8514a62671546ccd3ff4bc1. Push origin HEAD:refs/heads/test/csqtt-deploy-authenticated-sftp-20261126 выполнен, git ls-remote подтвердил тот же SHA, рабочее дерево после code commit было чистым. Main, release, runtime и сеть рабочих узлов не менялись. Новый CI не запускался ([skip ci]); сохранённые результаты адресных VPS-проверок относятся к содержимому этого коммита. Следующий связанный шаг — итоговая синхронизация журналов и отдельный documentation commit.

- 2026-11-27, FINAL-JOURNAL-SYNC: итоговый блок CSQTT_CORE_DEPLOY_LIFECYCLE_FINAL_838141F (SHA256 6f4855002b76fe2ba869ffc21c81e986e70c753cd7c2f15725ea672f1d4f0e41) дописан в оба журнала Amsterdam и оба журнала NanoPi; содержимое каждого прочитано обратно и сверено. До записи сохранены .bak-lifecycle-838141f-final; NanoPi hostname/model повторно подтверждены. Истории узлов сохранены отдельно. Отдельные amsterdam-master зеркала обновлены побайтно: SUMMARY SHA92069a23cf742bb425f8ca128a5369d18c442ebdec078f744097eb1d024c96b8, JOURNAL SHA2f9c7b04b7f68720af111721fde46fa0ccf5b21667df5d954019f2cd48906c3e совпадают с Amsterdam на момент этой записи. Через GitHub API после push подтверждено отсутствие нового workflow run: единственный старый run45796135833 SUCCESS относится к ff7f598. В отчёт добавлены опубликованный implementation SHA и результаты синхронизации. Закрывающий documentation commit и его remote SHA фиксируются финальным коротким блоком всех четырёх журналов с обновлением зеркал; рекурсивные коммиты только ради собственного SHA не требуются правилом раздела8. Реальные install/update/uninstall нового helper остаются непроверенными; стенд требует собственного допустимого IP и чистого снимка.

### 10.12. 2026-11-27 — CSQTT_CORE_FINAL_OFFLINE_AUDIT_20261127

- Владелец поручил продолжить самостоятельно после публикации Codex.
  Подтверждены чистое дерево и совпадение HEAD/remote c12bda06185fa6370c7e14da7493fe414e7a9d4d
  рабочей ветки test/csqtt-deploy-authenticated-sftp-20261126.
- Прочитаны автономный runner и его workflow, перечень тестов и условия
  fixture. На Moscow выполнен весь существующий offline runner с Go1.27.3,
  без внешних fixtures и с выключенными lifecycle scope variables.
  Результат: 29 групп PASS, 0 FAIL, 7 штатных SKIP; race, vet, Linux ARM64
  compile PASS. Лог /tmp/csqtt-final-offline-audit-20261127.V6x2qr.log.
  Это первый полный offline прогон финального кандидата, а не live acceptance.
  GitHub Actions нового SHA не запускался; local compile не заменяет
  native ARM64 CI или реальный remote lifecycle.
- Read-only проверка ресурсов: около 1084 MiB доступной RAM, 3.1 GiB
  свободного диска, /tmp 806 MiB свободно. Служба существующего QEMU lab
  активна, SSH по-прежнему слушает только 127.0.0.1:22239. Tailnet inventory
  содержит три рабочих узла, отдельный lab peer не подтверждён. Новый
  разрешённый endpoint и чистый снимок не предоставлены. Не создавались
  новые VM/сети, не менялись маршруты, firewall, существующая лабораторная
  или рабочая установка. Не утверждается, что памяти/диска заведомо
  достаточно для ещё одного гостя.
- Изменения только документации, не production pin или исходный код.
  Следующий необходимый этап — отдельная штатно авторизованная VM с
  подтверждённой адресацией и чистым baseline; настоящий install/update/
  uninstall/rollback остаётся непроверенным. Не повторять локальные тесты
  вместо этой приёмки. Журналы синхронизировать по разделу8.

### 10.13. 2026-11-27 — CSQTT_CORE_MOSCOW_DISK_CLEANUP_20261127

- Владелец поручил освободить место на Moscow и продолжить Deploy.
  Проверены hostname, df/free, du системных каталогов и worktrees,
  процессы сборки, состояние лабораторной VM, текущий Git HEAD.
- Удалён только воспроизводимый GOCACHE штатным go clean -cache -testcache
  после проверки пути /root/.cache/go-build и отсутствия активной Go-сборки.
  Свободное место: 3248173056 -> 5085995008 bytes (+1837821952 bytes).
  Заполнение 93% -> 88%. Сохранены зависимости, Chromium, исходники,
  журналы, архивы, QCOW2 и рабочие службы. Никакие пакеты не удалялись.
- SHA256 сохранённого ARM64 lifecycle helper совпадает с pin:
  03d312495b9382d1c61966ae14276d947b346d83e8514a62671546ccd3ff4bc1.
  Существующая csqtt-core-deploy-lab-20261125.service активна.
- Повторный read-only аудит: около 1145 MiB доступной RAM, SSH гостя
  по-прежнему только 127.0.0.1:22239, отдельного lab peer нет;
  отдельный допустимый endpoint и чистый baseline не подтверждены.
  Удаление кэша не решает адресацию. Не запускались мутации гостя,
  создание сетей/VM, изменение проверок, install/update/uninstall.
- Изменяется только документация. Реальная приёмка остаётся открытой.
  Полный offline runner уже PASS в 10.12, без необходимости не повторялся.

### 10.14. 2026-11-27 — CSQTT_CORE_SERVER_ARCHITECTURE_CATALOGUE

- Владелец потребовал поддержки всех трёх серверных архитектур оригинала.
  Проверены clean HEAD f89fe662914c0c52853a07e0d8e77807ba0fb38d и
  upstream 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806, DeployOperations.kt
  181–201, текущие asset pins, lifecycle и build scripts.
- Добавлены server_architecture.go и тесты: AMD64/ARM64/ARMv7, все
  upstream aliases, сопоставление имён Core8, ELF class/e_machine/endianness,
  отклонение неоднозначного вывода, неизвестной архитектуры и чужого ELF.
  Существующий requireARM64Machine и verifiedAssets используют общий
  каталог, но сохраняют ARM64-only execution gate и точный исходный pin.
  AMD64/ARMv7 не считаются утверждёнными пакетами; формат ELF сам по себе
  не доказывает происхождение, ABI или работоспособность сервера.
- 5 целевых групп race PASS, 5 групп ARM64 QEMU PASS, go vet, bash -n,
  git diff --check PASS. ELF fixtures являются инертными заголовками.
  Логи /tmp/csqtt-architecture-catalogue-20261127{,-arm64}.log.
  Новые три группы включены в required offline runner.
- На Moscow найдены Rust x86_64/aarch64 targets и gcc, но ARMv7 target
  и arm-linux-gnueabihf-gcc не обнаружены. Новых серверных ядер не собрано,
  не передано и не запущено. Сохранены прежние installer/helper pins,
  ownership, scope, сеть и службы. Изменённый helper ещё не собран
  в эксплуатационный пакет и не прошёл live acceptance.
- Следующий этап: воспроизводимые серверные сборки из тех же адаптированных
  Core8-исходников, отдельная проверка ABI/зависимостей и SHA каждого
  бинарника, затем согласованная интеграция пакетов с installer/lifecycle.
  Поддержка исполнения всех трёх архитектур пока не завершена.

### 10.15. 2026-11-27 — CSQTT_CORE_AMD64_BUILD_CANDIDATE

- На Moscow проверены исходники .csqtt-core-unified-253-final-with-47005-20261122
  через FINAL/tree_digest из derive-csqtt-core-unified-linux-253.py:
  все три дерева совпали, rust-server SHA 2c03df9581e87fe9e1e9ab0baaa7549dadaa8d2c32f5f62cb180193de2cb605a.
  Rust/Cargo 1.97.1, offline locked metadata PASS.
- Отдельный target: /srv/development/isolated-checkouts/.csqtt-core8-amd64-candidate-20261127/target.
  Сборка cargo +1.97.1 build --locked --offline --release --target
  x86_64-unknown-linux-gnu --jobs 1; первые два лимита 160/300 секунд
  не хватили, второй exit 124. Кэш сохранён; при обнаружении работающего
  Cargo не запускали конкурирующий процесс. Финальный повтор с лимитом 900
  секунд завершился, журнал build.log: Finished release in 2m17s.
- Готовый ELF target/x86_64-unknown-linux-gnu/release/csqtt:
  11378352 bytes, ELF64 little-endian x86-64 PIE, SHA256
  56435cc0e443b2e909064cdcf5add390369fa0e317be51d74c60119f336c1f31.
  readelf: libstdc++.so.6, libc.so.6, libgcc_s.so.1, libm.so.6;
  GLIBC_2.39, CXXABI_1.3.7, GCC_4.2.0. Amsterdam glibc 2.43,
  CXXABI до 1.3.17, GCC до 14.0.0: предварительная статическая
  проверка совместимости, не live runtime. Порты 47000/47002 без
  слушателей в host namespace на момент проверки.
- Источник и прежний ARM64 pin 8cd789e33428f96e183ae3da326dee907496f11536fbaf6cdab5da339262701d
  повторно проверены без изменений. AMD64 не запускался, не передавался,
  не добавлен в approvedServerAsset. Нет live acceptance или production promotion.
- ARMv7: QEMU-arm присутствует, Rust target отсутствует, apt-cache и
  apt-get -s подтвердили наличие gcc/g++ arm-linux-gnueabihf и armhf sysroot.
  Пакеты не установлены, сборка ARMv7 ещё не начата. Рабочие службы
  не изменены. Следующий этап — подготовить ARMv7 toolchain, проверить
  сборку и затем отдельно провести приёмку новых серверных архитектур.

### 10.16. 2026-11-27 — CSQTT_CORE_ARMV7_TOOLCHAIN_BUILD_START

- Проверены clean HEAD/remote 84a0aa93c7a2a8e2c46ca9a39ec425244925d1b1,
  исходные SHA ARM64/AMD64, ресурсы Moscow (4.2 GiB disk available,
  1689 MiB RAM available). apt-get -s: 19 new packages, 0 upgrades/removals.
- По запросу владельца установлен только cross-toolchain через apt-get
  --no-install-recommends install gcc-arm-linux-gnueabihf
  g++-arm-linux-gnueabihf libc6-dev-armhf-cross; exit 0, GCC/G++ 14.2.0,
  журнал /tmp/csqtt-armv7-toolchain-20261127.log.
- rustup target add armv7-unknown-linux-gnueabihf --toolchain 1.97.1:
  PASS; установлены все три Rust target. Скомпилирован инертный C ABI
  probe (sizeof(void*) == 4), readelf ELF32 little-endian ARM,
  EABI5 hard-float, qemu-arm -L /usr/arm-linux-gnueabihf PASS;
  временный probe удалён. Это проверка toolchain, не runtime CSQTT.
- FINAL source hashes повторно совпали. В отдельном target
  /srv/development/isolated-checkouts/.csqtt-core8-armv7-candidate-20261127/target
  начата offline locked release ARMv7 сборка Rust1.97.1, jobs1,
  arm-linux-gnueabihf gcc/g++/ar, timeout900s. Повторный вызов отказался
  запускать второй Cargo; подтверждён PID 1349337, правильный cwd и
  build.log с продвижением компиляции зависимостей. На момент проверки
  в 14:09:56 MSK финального ELF ещё нет. Статус не считать успешной сборкой.
- Не изменены pins, установщик, рабочие приложения, VM или маршруты.
  Свободно около 3.7 GiB на момент проверки. Следующий этап:
  проверить фактический exit, ELF ABI/зависимости/SHA; не включать
  непроверенный артефакт в production.

### 10.17. 2026-11-27 — CSQTT_CORE_ARMV7_BUILD_CANDIDATE

- Проверен build.log в .csqtt-core8-armv7-candidate-20261127:
  offline locked release Rust1.97.1 завершён за 8m18s, last-build-exit=0.
  В 14:12:32 MSK ещё шла компиляция зависимостей; в 14:27:22 подтверждён
  готовый ELF. Размер 7876704 bytes, SHA256
  718fdcd3a899205e9ec66041203939c16e9101ece7134d2c0b65f28e239a1cc4.
  ELF32 little-endian ARM EABI5 hard-float, dynamic PIE,
  interpreter /lib/ld-linux-armhf.so.3, NEEDED libstdc++.so.6,
  libc.so.6, libgcc_s.so.1, libm.so.6.
- Повторно проверены FINAL tree hashes и SHA всех трёх бинарников.
  Сборки AMD64/ARM64/ARMv7 существуют; наличие ELF и успешная сборка
  не означают runtime acceptance. ARMv7 и AMD64 остаются кандидатами,
  не добавлены в approvedServerAsset. Не выполнялись установка,
  передача, запуск сервера или изменение рабочих служб/сетей.
- Свободно 3.4 GiB на Moscow. Следующий этап: отдельные проверки
  совместимости и приёмка кандидатов, затем интеграция в пакет.
  Действующие ARM64-only gates и pins сохранены.

### 10.18. 2026-11-27 — CSQTT_CORE_THREE_ARCH_STATIC_ABI

- Moscow clean HEAD/remote 202111fef3045cc779ecf252e4945ac91602e9de.
  Rechecked sizes, SHA256, ELF headers, interpreters and dependencies of all
  three exact candidates; added read-only adapt/audit-core8-server-abi.py.
  Audit checks exact reviewed candidate size/hash, class/machine/endianness,
  interpreter, dynamic dependency set, absence of RPATH/RUNPATH/TEXTREL,
  ARMv7 EABI hard-float, v7/VFP/NEON attributes and per-library version
  requirements against version definitions in matching local build sysroots.
- Actual static audit: AMD64 27, ARM64 16, ARMv7 24 required library
  version nodes present. JSONL /tmp/csqtt-three-architecture-abi-20261127.jsonl.
  Negative checks 5/5 (wrong architecture/size, truncated input, symlink,
  missing provider, provider wrong architecture). No candidate executed.
  ARMv7 requires ARMv7-A hard-float/NEON-capable environment; AMD64 and
  ARMv7 candidates require GLIBC_2.39. Version-node check is not full
  symbol relocation or execution proof; not a claim of universal Debian/Ubuntu
  compatibility. No production pins, execution gates, installer or services
  changed. No real remote deployment or live acceptance. Next: separate
  authorized runtime acceptance and package integration after acceptance.

### 10.19. 2026-11-27 — CSQTT_CORE_MULTIARCH_LOCAL_CLI

- Moscow lab inventory: free disk 3.4 GiB, available RAM 1819 MiB.
  qemu-system-aarch64/arm and qemu-aarch64/arm present;
  qemu-system-x86_64 and /dev/kvm absent. Existing ARM64 deploy VM and
  tunnel active; two QEMU processes (CSQTT and unrelated VM) untouched.
  No clean, separately authorized three-architecture deployment lab established.
- Rechecked FINAL source tree and SHA256 of all three candidates; PASS.
  Existing offline Go architecture/integrity/remote-architecture fixture
  test groups 6/6 PASS. Mutation scope variables unset.
- Reviewed exact Rust main.rs CLI branches: --help and --protocol-revision
  return before root check and service startup. Local namespace probe:
  no routes, CapEff/CapBnd zero, NoNewPrivs=1. Tested only these two flags
  using timeout15s, separate user/network namespace, stripped capabilities,
  clean environment; no server mode, no transfer or service changes.
- Actual AMD64 native and ARMv7 QEMU-user CLI PASS: CSQTT-WIRE-3,
  help shows UDP47000, HTTPS47002, /etc/csqtt-core. ARM64 CLI attempt
  exited 1 with no result; pinned package mode0600 observed, exact cause
  unconfirmed. Did not modify permissions or retry via another route.
  Previous ARM64 evidence remains distinct from this attempt.
- CLI values are not listening-port or data-plane evidence. No real
  install/update/uninstall, remote acceptance, live VK traffic, or production
  promotion. No operational changes to existing services, pins or guards.
  Next: authorized isolated runtime acceptance; no claim that three
  full VM targets are available. Do not remove existing gates.

### 10.20. 2026-11-27 — CSQTT_CORE_MULTIARCH_LAB_PREP

- По запросу владельца подготовлены отдельные заготовки стендов на Moscow,
  без изменения существующих CSQTT/HydraRoute VM. Исходный HEAD/remote
  26f5debf33d510e8d773057ab0a5db983d35780a; clean. Изначально 3.4 GiB
  disk free, 1816 MiB RAM available, /dev/kvm отсутствует. QEMU ARM
  уже был установлен, x86 отсутствовал. apt simulation: 3 new packages,
  zero upgrades/removals; установлен qemu-system-x86 10.0.13 с seabios
  и ipxe-qemu; журнал /tmp/csqtt-qemu-x86-prep-20261127.log. Все три
  эмулятора QEMU 10.0.13 доступны. Existing lab PIDs 1057321/1338051
  сохранились; unrelated QEMU PID1230655 не затронут. Старый локальный
  HTTP47084 недоступен (HTTP000); не восстанавливался в этом этапе.
- Отдельный каталог /srv/development/isolated-checkouts/csqtt-multiarch-lab-prep-20261127
  с amd64/arm64/armv7. Загружены из Debian trixie APT (download only)
  debian-installer-13-netboot-{amd64,arm64,armhf}, version 20250803+deb13u8,
  сверены SHA256 из APT metadata:
  amd64 00ff9a603bb4938411510a69e261c4ce4dda2ec7709f6f8e40457cceb8104c70;
  arm64 7c182987f0288aa6fd7c605b17c043ce19738b0a7af2ebd6192a91833f32cf36;
  armhf a1ab085e369bcf1959a0963788708bc7b3f0fe5f881e4c5a8fd9dca23091ecb0.
  APT warning unsandboxed download due private root dir; SHA checks PASS.
  Извлечены только text installer kernel/initrd.gz; первый strip-components=9
  оставил подкаталог amd64 и проверка отказала; исправлено перемещением двух
  файлов в boot и strip-components=10 для остальных. Все файлы проверены.
- Созданы три новых sparse QCOW2 empty.qcow2 3 GiB virtual /196 KiB
  initial allocated, qemu-img check PASS 3/3. QMP preflight 3/3 with
  machine q35/max, virt/cortex-a57, virt/cortex-a15 respectively,
  TCG 512 MiB/1 vCPU, -S paused, no NIC, read-only disk, official
  installer kernel/initrd, query-status and quit. No guest boot, OS
  installation, network forwarding, SSH credentials, service or payload
  staged. Logs each arch/qmp-preflight.log; exact file hashes/size/state
  saved PREP-INVENTORY.json. No old VM disk reused or overwritten.
- Free disk 2.9 GiB after prep (~474 MiB media + disk stubs), insufficient
  to assume three populated 3 GiB disks fit. Plan sequential use, preserve
  sufficient host free space. Full labs require clean OS with separate
  authorized identity/connection, acceptance and sufficient storage.
  QMP proof is configuration only, not boot or runtime/Deploy acceptance.
  Existing mutation scope, ARM64-only execution gate and pins unchanged.

### 10.21. 2026-11-27 — CSQTT_CORE_OLD_BACKUPS_CLEANUP

- По запросу владельца проверены старые резервные копии CSQTT на Moscow.
  Измерены размеры, даты, типы, точные пути; не читались секреты.
  Удалены только явно устаревшие backup dirs
  /srv/development/migrated-root/csqтt-backup-20261006 (69287 logical bytes)
  и /srv/development/migrated-root/lalune-csqtt-backup-20261007 (10336176 bytes).
  Проверены отсутствие symlinks/mountpoints, точные realpath, затем
  rm -rf --one-file-system с двумя явными путями и readback отсутствия.
  Доступно до 3011092480, после 3021520896 bytes, прирост 10428416 bytes.
- Снимок snapshot-pre-upgrade-20261117 (994 MiB) сохранён: точка
  восстановления существующей VM, более новая равноценная копия не
  подтверждена. Исходники, актуальные сборки, компиляторные кэши,
  журналы, остальные проекты и диски VM не удалены. CSQTT lab/tunnel
  активны с прежними PID1057321/1338051. Свободно ~2.9 GiB.
  Установка Debian в новые VM не начата; очистка старых backup dirs
  практически не решает дефицит диска. Следующий безопасный вариант —
  отдельно проверить воспроизводимые промежуточные build caches.

### 10.22. 2026-11-27 — CSQTT_CORE_CARGO_INTERMEDIATES_CLEANUP

- Владелец запросил удаление крупного объёма данных. На Moscow проверены
  размеры Cargo target AMD64 (430 MiB), ARMv7 (397 MiB), ARM64 (850 MiB),
  отсутствие активных cargo/rustc, точные пути и SHA готовых ядер.
- Удалены исключительно воспроизводимые подкаталоги deps, build,
  .fingerprint, incremental, examples в host/target release трёх
  явно указанных Cargo target trees. Проверены realpath, отсутствие
  mounts (в том числе вложенных), сохранение готового csqtt вне путей
  удаления. Исходники, toolchain, Cargo registry, готовые ядра, журналы,
  VM/snapshots и другие проекты не удалены.
- После очистки SHA всех трёх финальных бинарников повторно совпали.
  Доступно до 3021463552, после 4748787712 bytes; прирост 1727324160 bytes
  (~1.61 GiB). df -h: 4.5 GiB available, 89% used. CSQTT VM и tunnel
  active, прежние PID1057321/1338051. Повторная компиляция потребует
  восстановления промежуточного Cargo cache; новых испытаний или
  установки гостевых ОС не проводилось.

### 10.23. 2026-11-27 — CSQTT_AMD64_DEBIAN_INSTALLER_BOOT

- Owner requested actual Debian installer startup. Moscow disk free
  4.5 GiB, RAM available 1604 MiB. Verified exact installer kernel/initrd
  SHA256 from prep and new empty QCOW2. Launched generic Debian 13 AMD64
  installer in separate QEMU TCG VM (q35/max, 512 MiB, 1 vCPU, no NIC,
  no host port forwarding, private Unix console/QMP sockets, dedicated
  writable 3 GiB disk). PID1355668, QMP query-status running=true.
  Serial log confirms kernel startup and Run /init as init process.
- Directory /srv/development/isolated-checkouts/csqtt-multiarch-lab-prep-20261127/amd64,
  installer-console.log, installer.pid, installer-qmp.sock and
  installer-console.sock. No CSQTT payload, SSH credentials, or guest
  network configured. Netboot media needs package source to complete
  OS installation; not a completed guest or accepted deployment target.
  Existing CSQTT lab/tunnel unchanged PID1057321/1338051 active.

### 10.24. 2026-11-27 — CSQTT_DEPLOY_MANAGER_REGRESSION

- Owner requested routine DeployManager verification. Moscow HEAD
  33eb440676f347f68165d04bd9e6c1cf62c85320 matched origin, clean.
  Verified pinned local assets in /tmp/csqtt-deploy-manager-core-assets-ci-20261125
  (installer SHA18b8fba... and ARM64 SHA8cd789e...).
- Actual Go1.27.3 native test -race -count=1 -timeout=100s -v:
  36 top-level PASS, 0 FAIL, 3 SKIP, exit0; package time3.926s.
  Local authenticated SFTP fixture used ephemeral keys and stdio,
  no network listener. Lifecycle install/update/remove/rollback,
  cancellation, malformed results and architecture tests passed
  using mocks/inert fixtures. go vet PASS.
  Log /tmp/csqtt-deploy-manager-regression-20261127.log.
- Skipped recorded ARM64 inventory fixture, real remote transport and
  remote lost-session cleanup tests (no corresponding environment
  parameters). No live deployment or server execution performed.
  Architecture catalogue recognizes all three, approved payload
  and live install path remain ARM64-only. No production changes.

### 10.25. 2026-11-27 — CSQTT_DEPLOY_CONTROLLER_REGRESSION

- Continued routine local controller testing. Verified relevant controller
  source/tests unchanged since 838141fbd7c2441f09aa87d5880c828fffe61902.
  Existing ARM64 controller test binary under candidate-2 run with QEMU-user.
- 3/3 progress, exact result marker and complete inventory report groups
  passed; 6/6 local synthetic credentials/API authorization and preservation
  groups passed (temporary config/home, synthetic credentials, httptest).
  Total 9 PASS, 0 FAIL for this selected run. Logs
  /tmp/csqtt-controller-progress-regression-20261127.log and
  /tmp/csqtt-controller-api-regression-20261127.log.
- No actual panel update, browser run, real remote installation or full
  controller-to-installer process acceptance in this step. Existing live
  services, deployment gates and pins unchanged. No production credentials used.

### 10.26. 2026-11-27 — CSQTT_DEPLOY_REMAINING_OFFLINE_CHECKS

- Relevant browser/controller sources unchanged since previously tested
  lifecycle code 838141f. Static panel contract PASS: 66 fixed buttons,
  7 tabs, 38 API paths. Reused recorded ARM64 inventory report
  /tmp/csqtt-deploy-vm-readonly-inventory-20261125.txt: previously skipped
  TestRecordedARM64GuestInventory passed Go race test, exit0.
- Added read-only browser regression adapt/test-csqtt-deploy-ui-status-offline.py.
  Chromium1194, all HTTP routes intercepted; ordinary UI clicks open
  historical status/progress, no POST or live controller. Four scenarios PASS:
  completed without confirmed installation -> neutral; running then unknown
  terminal status -> unknown/error UI; transient HTTP503 -> recovery without
  false success; persistent HTTP503 -> unknown outcome. Zero mutating HTTP
  requests assertion PASS. Initial temporary test erroneously called
  private JS function; corrected test to use UI buttons; production unchanged.
- Logs /tmp/csqtt-recorded-inventory-regression-20261127.log and
  /tmp/csqtt-deploy-ui-status-regression-20261127.log. Cumulative recent
  Go test groups 46 PASS (37 manager +9 controller), 0 FAIL, two remote
  tests still unrun. Browser scenarios counted separately. No actual
  remote deployment, live connection or panel update. Existing earlier
  full mock lifecycle/browser evidence not counted as new.

### 10.27. 2026-11-27 — CSQTT_DEPLOY_REMOTE_EVIDENCE_REVIEW

- Reconciled two opt-in network groups skipped in recent local regression
  with historical evidence in AGENTS section 10.3 and
  adapt/CSQTT-DEPLOY-INTEGRATION-REVIEW-2026-11-26.md. Recorded prior
  TestRemoteTransportRealEndpoint PASS24.93s, 266240 inert bytes,
  rename/readback and two-object staging; TestRemoteTransportLostSessionCleanup
  PASS6.38s, reconnect for cleanup and verified directory absence.
  Historical network was Termux ARM64 to Moscow, no actual installation.
- Compared b29c8c9e9add41cc52ba6e8de758bbdf83792537 to 7f2e0d3:
  remote_transport_test.go/staging_contract.go unchanged; remote_transport.go
  changes limited to requireRemoteARM64, inventory read-only result handling,
  and peer filename allowlist. Core SFTP transfer/cleanup code unchanged.
  Historical evidence not promoted to fresh HEAD network acceptance.
  Current host/key opt-in environment variables absent; no new remote SFTP
  test, credentials, deployment or guard changes. Current /tmp strict
  staging-directory count zero. AMD64 installer still running at locale
  prompt; no installed OS. Tailnet three existing hosts online.
- Recent regression remains 46 PASS, two network groups not rerun.
  Prior network evidence accounted for separately. Full live lifecycle
  and multiarchitecture package acceptance remain open.

### 10.28. 2026-11-27 — CSQTT_DEPLOY_ACCEPTANCE_RECONCILIATION

- Новый запрос: сверить CSQTTR2.5.3, архитектуры AMD64/ARM64/ARMv7, провести только недостающие допустимые проверки, подготовить отдельную нейтральную среду, сохранить службы Amsterdam46000/46002,46100/46102,48000/48002 и панель NanoPi. Начальный HEAD/remote5420d649cde69fcc8ea7d7d4ee1696b0470ec02a совпали, дерево чистое. Прочитаны инструкции AGENTS, история10.12–10.27, два журнала Amsterdam, каталог архитектур, ABI audit, lifecycle/transport/controller tests, кандидат установщика и original DeployOperations/DeployManager/SshTransportConnection на84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806. rg на Moscow отсутствует; первая попытка listing завершилась FileNotFoundError, чтение продолжено Path.glob без установки пакетов.
- Учтены ранее пройденные46 Go групп, static ABI трёх бинарников, AMD64 native/ARMv7 QEMU CLI, process/browser fixtures и исторические remote SFTP. Не повторены. В Amsterdam появился отдельный AMD64_NEUTRAL_DPKG_LIFECYCLE:8 assertions на инертном deb в отдельном dpkg-root; это не DeployManager и не автоматический rollback. Каталог трёх архитектур завершён, но approvedServerAsset и exec path сохраняют ARM64-only; новые AMD64/ARMv7 payload не приняты и не подключены.
- Владелец подтвердил отсутствие готовой VM/нового endpoint и разрешил подготовить отдельное окружение для нейтрального пакета. AMD64 installer PID1355668 остаётся на этапе Debian installer, NIC отсутствует. На Moscow доступны4.5GiB disk,806MiB /tmp и1282MiB RAM; cloud-localds/genisoimage/QEMU имеются, debootstrap/nspawn отсутствуют. Найден отдельный immutable Debian13 ARM64 base QCOW2(431423488bytes/3GiB virtual), без backing file/corrupt flag. Рассматривается новый copy-on-write ARM64 guest с собственной UEFI/seed, без NIC/forwarding/host mounts; старые VM не затрагиваются.
- При сверке performUninstall обнаружена избыточная зависимость от локального server ELF: upstream загружает только script, runRemoteLifecycle до action ветвления вызывает verifiedAssets для server+baseline. Будет выполнена новая адресная регрессия, затем исправление только подтверждённого случая. Проверки trust/identity/scope не снимаются.

- NEUTRAL-VM-PREP: создан новый csqtt-neutral-arm64-lab-20261127: отдельные COW overlay/UEFI/seed поверх неизменённого Debian13 ARM64 base,512MiB/1vCPU, NIC/forwarding/shared host mounts отсутствуют. MANIFEST.json содержит argv и SHA base/test. В репозиторий добавлен test-neutral-package-qemu-guest.py: запускается только root в QEMU/KVM с hostname csqtt-neutral-* и единственным lo, отказывается при Core runtime/config. Только инертные deb без maintainer scripts/исполняемого payload; настоящий dpkg и SQLite. Никакие Core pins/installer gates не подменяются. Это отдельные ОС/пакетные проверки, не remote DeployManager и не автоматический Core rollback. После результата guest выключается; успех загрузки/тестов ещё проверяется. Откат среды — остановить только новую VM и пересоздать её overlay из сохранённого base, старые VM/службы не затрагиваются.

- UNINSTALL-DEFECT: новый Test253UninstallWithoutReplacementPayload воспроизвёл2 FAIL до исправления (без server ELF; только candidate script); install/update без payload и corrupt-script отказали корректно. Точечное изменение runRemoteLifecycle: verifiedAssets требуется только install/update, uninstall продолжает проверять точный pinned lifecycle script, scope, SSH identity, ARM64, inventory/ownership и postcheck. SHA pins не ослаблены.7 затронутых групп native Go race PASS, новый тест ARM64 QEMU PASS, vet и новая ARM64 candidate сборка PASS. Логи в /srv/development/isolated-checkouts/csqtt-acceptance-evidence-20261127, red log /tmp/csqtt-uninstall-no-payload-red-20261127.log. Новый helper SHAcbcf09bc03e3d1189253ab7ec34cf53f2e2be5e2813623e999096790c0280914; controller lab pin ещё будет обновлён и проверен отдельно.

- ARM64-CLI-ISOLATED: для ранее незавершённого ARM64 CLI случая создана отдельная временная копия точного ELF SHA8cd789e... с mode0500; исходный asset mode/SHA не изменены. Единственные argv --protocol-revision/--help, рассмотренные ранние return в original Rust main; отдельные user/net/mount/pid namespaces, CapEff/CapBnd=0, NoNewPrivs, пустой env и отсутствие routes, timeout20s. Результат PASS: оба CLI, CSQTT-WIRE-3 и порты47000/47002. Временная копия удалена, серверный режим/передача/установка отсутствуют. Причина старого exit1 не объявляется доказанной; новый запуск отличается изолированной исполняемой копией, существующие gates не менялись. Лог /srv/development/isolated-checkouts/csqtt-acceptance-evidence-20261127/arm64-cli.json.

- HELPER-INTEGRATION: обновлён исключительно laboratory helper pin на cbcf09bc03e3d1189253ab7ec34cf53f2e2be5e2813623e999096790c0280914 после пересборки изменённого helper; прежний inventory pin277e9873... и server8cd789e.../installer3ef1b397... не менялись. Bridge5 групп race PASS, ARM64 controller test сборка PASS. Process fixture дополнен отсутствием replacement payload при uninstall и2 прерываниями exec: exit255 после прогресса и после неоднозначного success marker. Подтверждены один запуск команды, отсутствие ложного успеха и сохранение staging при неизвестном исходе (фикстура затем удаляет только собственные инертные файлы). Direct actual ARM64 helper и authenticated HTTP API→controller→helper прошли по7/7 сценариев; SSH commands simulated, SFTP stdio настоящий; реальный installer/SSH lifecycle не запускался.

- PROGRESS-DEFECT: дополнительная сверка execResult/progress с upstream numeric regex выявила NaN: Go ParseFloat принимает NaN, сравнения диапазона его не исключают. Новый Test253LifecycleProgressRejectsNonFinite воспроизвёл FAIL; добавлено math.IsNaN без изменения нормального числового прогресса, targeted race PASS (NaN/Inf/out-of-range/обычный0.5). Требуется финальная пересборка и обновление lab helper pin.
- NEUTRAL-VM-RESULT: настоящий offline Debian ARM64 QEMU guest выполнил6/6 dpkg/SQLite checks и штатно poweroff (console.log содержит machine=aarch64, только lo). SHA нейтральных deb1.0=1011bb67c8f479b33b089770fc90244c5e9f421975833be325af144edbbe4830,2.0=4e22e2f9d9a70d0a11fd8f57963d7164c7c59fd1c42f4e4296cb8ad709c93bfb. SQLite fixture вне package payload; dpkg её не мигрирует. Это реальное ОС-исполнение, но не Core installer/rollback/SSH. После результата preflight тестового guest script вынесен до записи result.json и заменён на явные проверки, действующие с python -O; проверка отказа на Moscow PASS без записи /var/lib/csqtt-neutral-lab. Успешный guest прогон относится к исходному SHA script в MANIFEST; после изменения guard повторены только отрицательные проверки host refusal, сами package steps не менялись.

- FINAL-CANDIDATE: после исправления NaN выполнены vet, ARM64 helper/controller test builds, новый progress regression под QEMU и полный authenticated API process fixture7/7 с окончательным pin285c8882a122ab146a1a89df488d1336ac9529b13856c5cc8ec028fb4fcb3d64 — PASS. Предыдущие неизменённые standalone тесты повторно не запускались. Финальный bundle /srv/development/isolated-checkouts/csqtt-acceptance-evidence-20261127/candidate-final; git diff --check PASS. API fixture остаётся simulated SSH commands/реальный local stdio SFTP, не remote install. Прежние inventory/server/installer pins неизменны.

- FINAL-COMPONENT-STATUS:
  - Полностью реализованы в разрешённой ARM64 lab области: SSH/SFTP authentication/host-key и integrity staging, inventory/identity/ownership/scope, последовательности install/update/uninstall, сохранение config/SQLite, execResult с неизвестным исходом без повтора, cleanup, bridge/API/progress/результат. Реальный полный lifecycle ещё не принят; это статус кода, не эксплуатации.
  - Каталог AMD64/ARM64/ARMv7 и static ELF/ABI/SHA проверены, все три CLI реально исполнены (AMD64 native, ARM64/ARMv7 QEMU-user). Целевые пакеты AMD64/ARMv7 собраны, но approvedServerAsset/installer/lifecycle integration остаются незавершёнными; требование полного Deploy этих архитектур FAIL.
  - Новые доказательства: uninstall red2 FAIL→5 subcases PASS;7 связанных manager race групп+1 progress race;5 bridge race;по1 новой ARM64 группе uninstall/progress;final API process7/7;ARM64 CLI2/2;neutral ARM64 full VM dpkg/SQLite6/6;host refusal script PASS. Исторические46 Go/browser/SFTP/ABI не пересчитаны как новые. В матрице разграничены native/QEMU, локальное исполнение, фикстуры и настоящий SSH.
  - Открыты обязательные A0–C1: реальный Core install/update/uninstall и automatic rollback/rollback_failed, обрыв SSH в разных стадиях и отсутствие повтора, реальная UI-интеграция, сохранность чужих ресурсов; все три архитектуры пока NOT TESTED по этим критериям. Нейтральный dpkg/ручной downgrade/отказ повреждённому пакету не доказывают автоматический rollback Core.
  - Подготовлены отдельные adapt/CSQTT-DEPLOY-ACCEPTANCE-MATRIX-2026-11-27.md, adapt/CSQTT-DEPLOY-ISOLATED-LAB-REQUIREMENTS.md и индекс evidence/deploy-acceptance-20261127.json. В runbook указаны собственный IP/SSH/root/host-key/machine-id, Debian/Ubuntu ABI(GLIBC_2.39), ARMv7 hard-float/NEON, зависимости/TUN, бюджет VM, чистый snapshot, fault injection и восстановление только лабораторного overlay. Новая offline VM без NIC не объявлена подходящим Deploy endpoint.
  - Новый ARM64 neutral guest завершился штатно, pidfile отсутствует; SHA base повторно совпал. Старые VM не менялись. На Amsterdam read-only подтверждены active PID1409/1649/1308 и порты46000/46002,46100/46102,48000/48002 внутри соответствующих network namespaces; host47000/47002 свободны. Панель NanoPi не менялась. Следующий шаг — commit/push только текущей ветки, сверка HEAD и синхронизация журналов.

- PRE-PUBLISH: подготовлены10 целевых файлов (два runtime fixes, lab pin, адресные regression fixtures, neutral guest scenario, матрица/runbook/evidence и AGENTS). Python AST/diff check PASS, SHA окончательного helper285c8882... совпал с controller lab pin. GitHub API подтверждает только старый SUCCESS45796135833 наff7f598; новый CI не заявляется. Commit будет [skip ci], поскольку связанные VPS-проверки выполнены и повторять прежние широкие suites без изменений не нужно. Публикация только test/csqtt-deploy-authenticated-sftp-20261126; без release/main/production.

- PUBLISHED-AND-SYNCED: code commit eb5c94e549761f2cdc809f109b554a83a0015de2 опубликован (10 файлов,704 insertions/9 deletions); remote HEAD и чистое дерево подтверждены. Подробный блок10.28, матрица и runbook доставлены в оба журнала Amsterdam и оба журнала NanoPi, прочитаны обратно; SHA блока3735de028fd92dc2f24fe0c6342527aecc4979ea18fcfca71c1e042beb7165a0. Первая попытка NanoPi дала Connection closed by UNKNOWN port65535; повторные read-only hostname и listener127.0.0.1:2226 подтвердили восстановленный доступ, повторён только неудавшийся перенос тем же каналом. Службы/туннель не перезапускались. NanoPi hostname/model подтверждены, backups и отдельные amsterdam-master зеркала побайтно сверены. Этот doc-only commit фиксирует результат; его SHA и завершающий remote/clean check дописываются короткой записью всех четырёх журналов. Тесты не повторяются ради документации.

## 2026-12-01 — STOCKHOLM_CURRENT_WORKSPACE_AUDIT
- Operator clarified Stockholm VPS is the current development/build/lab host; Amsterdam is the journal/archive and GitHub access host. Verified both via Tailscale. Amsterdam snapshot 83dcbd0b9394848a7efb7bd2767dc849fd44974a, clean, 19 local commits ahead of T6 origin. Stockholm baseline source archive has this commit provenance, but extracted source and current candidate have no .git. Active candidate: /srv/projects/CSQTT-Core/development/source-83dcbd0/combined-review-20261201.
- Reviewed Stockholm lab journal, candidate source routing UI/config and acceptance matrix, and combined-local-regressions-20261201/report.json. All seven report log SHA256 values match, seven local fixture groups PASS; prior 12 Go scenarios reported PASS (not rerun). Three Debian13.8 guest readiness/dependencies, guest-local SSH/SFTP and ABI version nodes PASS; ARM64 exact approved Core8 CLI and read-only real manager A0 partial, 205/205 versioned imports match. Actual Core lifecycle, rollback, SSH interruption, end-to-end UI and AMD64/ARMv7 approved server assets remain open. No new runtime tests performed.
- GitHub via authenticated gh on Amsterdam: main ffaba6f80d54db04ed2be2b4effc9d4880a42d57; working branch test/csqtt-deploy-authenticated-sftp-20261126 at 0c8ca47790092f32d9a3752b070b09cae52ea8bc before documentation update. CI 45796135833 success on ff7f598 (AMD64/ARM64 offline manager); 24 Nov browser/native sing-box jobs success on c88e9ec, not current local candidate. Direct GitHub connector returned 404; gh read succeeded. No source publishing, main changes, release, or production mutation.
- Source inspection confirms fixed DIRECT first, movable conditional CSQTT, editable user rules, Rule Set checkbox/search registry, general SOCKS5 inbound and external SOCKS5 configuration; existing limit 15 user rules. Seven tabs include Direct as fifth and Route as sixth. Need verify real current candidate and complete catalogue/runtime, not equate older CI with current acceptance. Client ARM64, Deploy target AMD64/ARM64/ARMv7, Core UDP47000/TCP47002 isolated from Android 46000/46002. Next: reconcile candidate with Git history, preserve reviewed changes; review A0-A1 blockers and test evidence without claiming full acceptance.

## 2026-12-01 — CLAUDE_HANDOFF_CONTINUITY
- Operator reaffirmed that development tasks are delegated to Claude Code on Stockholm. Exact prior chat CSQTT old 27 could not be retrieved in full; reconstructed handoff from Stockholm journal and actual task 8–10 JSONL terminal result records (all success). Tasks 2–10 documented; task 1 completion not established. Claude Code 2.1.332 available, no active Claude/Codex process observed. Candidate combined-review-20261201; local fixture report 7/7 PASS, full suite not rerun. Task 9 also identified missing architecture-review runner registration and required Go-test presence checks; task 10 only changed README and workflow. Proposed next task 11: limited review/fix of remaining offline test registration and report scope, then independent diff/targeted test verification. No task dispatched in this context-recovery turn; no code/runtime changes. Continue sequential delegated work, verify outputs independently, journal every step.

## 2026-12-01 — CLAUDE_TASK11_SOURCE_CHECKPOINT
- Operator supplied last previous-chat handoff: README/workflow already updated and syntax checked; next unified source checkpoint and release-requirement review. Task 11 delegated to Claude Code Sonnet read-only in Stockholm combined-review-20261201. First CLI attempt failed argument parsing (prompt consumed by variadic --mcp-config); corrected with explicit -- delimiter, exit 0, terminal result success. Transcript journals/claude-task11-release-review-retry.jsonl. Claude confirmed outstanding architecture-review runner registration, mandatory Go test presence checks, and incomplete release acceptance; no source edits or new test execution by Claude.
- Independently verified base source.tar.gz SHA and all 364 original archive files against extracted baseline; initial inventory assertion detected two generated __pycache__ files, excluded only those without deleting originals. Current source has 366 regular source files: 10 modified, 2 added relative to base 83dcbd0b9394848a7efb7bd2767dc849fd44974a. Included report and seven hash-verified historical offline regression logs (7/7 PASS, not rerun); no VM images, external credentials, payload binaries or cache in checkpoint. Source snapshot and evidence remain local, no exhaustive secret scan claimed.
- Created /srv/projects/CSQTT-Core/development/source-83dcbd0/checkpoint-20261201-task11 with MANIFEST.json, CHANGES.json, csqtt-core-source-checkpoint.tar.gz and SHA256SUMS. Verified all 374 source/evidence entries by size and SHA after reading archive, and all three outer hashes. Archive SHA256 4050fda28de33611cd69e31098c46ec63c798989fa121088e66815056c0a8638; manifest SHA256 60175e1db6bdab107a8720ed4e7045f64c0783882e5ebe5ac115d50b62c1ac52. Total 1.1MiB. Snapshot includes AGENTS as at freeze, later journal updates separate. No runtime, code, production or release changes. Release not ready; A0 partial, A1–C1 outstanding as specified in matrix; exact candidate remote CI not run. Next task 12: address remaining offline test registration with focused review and targeted checks, then reassess release blockers.

## 2026-12-01 — CLAUDE_TASK12_13_OFFLINE_REGISTRY_AND_FIXTURES
- Operator reaffirmed division of work: Claude Code receives development tasks; ChatGPT independently reviews diffs, executes tests, verifies results, and records all work in both Amsterdam journals. Stockholm remains primary development host. Task 12 Claude Sonnet exit 0: isolated task12-registry-review changed only local Python runner, Go offline runner and CI workflow; added source-only architecture review, eight required Go tests, relevant path filters. Found three existing tests skipped without CSQTT_DEPLOY_LIFECYCLE_FIXTURE_ASSETS and one missing patch path. Independent bash syntax and architecture-source unittest PASS. Task 13 Claude exit 0: isolated task13-fixture-review changed only Go runner and workflow; unset inherited fixture variable, generate pinned two script-only files mode 0600 within private scratch using existing digest-verified generator, no installer execution or binary fixture, add patch path. Tests and pins unchanged. One test local only, two use synthetic SSH; no actual server contacted.
- ChatGPT independently reviewed both diffs and executed revised local suite: 8/8 PASS, all log SHA256 verified; report SHA256 1920b0c9c2e8ec8a84588f0f312ff171b52ef295bad67c84d478089a71c2569c. First Go runner attempt exit 2 before tests because CGO=0 and no C compiler on Stockholm (log bcd3567ad97fdf5efa956a2d361fc3af77867bc977f4c224fc26d22ff130f817). No host packages installed. Independently ran temporary validation copy with only race flag removed, using private Go1.26.8, original runner unchanged: 43 top-level groups PASS, exactly 7 expected fixture-dependent skips, go vet PASS, ARM64 cross-build PASS, exit 0. Log SHA256 571423da70019fef62d5121994c162841cc82a16e659ff1e0954928226c38156. Race remains NOT TESTED for this revision; no CI claim. Logs/transcripts Stockholm /srv/projects/CSQTT-Core/journals/claude-task12-registry.jsonl, claude-task13-fixture.jsonl, task13-offline-tests/, task13-go-offline.log, task13-go-nonrace.log.
- After verifying exact three-file diff and evidence, merged only those files into combined-review-20261201; SHA256 workflow e50d3f815c89ce1438eed8bb36b7b95582eae780a948a70d82e62d14d83d2067, Python runner 0e4e1919fdfbe563e869f875cfd5e8549936281abb5c0e27a2dcaff405bf38bc, shell runner ce0ce66edb45f7989a46fcdff8d1f42990fc08b80b9d9675e8114fe11804bc48. Earlier task11 frozen checkpoint preserved; runtime/source trust pins and services unchanged, no source publication, no remote CI or lifecycle. Disk 2.1GiB available. Next: review remaining release requirements, particularly race-capable test environment and source/Git reconciliation; real server acceptance remains outstanding.

## 2026-12-01 — CLAUDE_TASK14_16_RELEASE_CONTRACT_AND_ACCEPTANCE
- Task 14 Claude Code Sonnet read-only review exit 0 on Stockholm, transcript journals/claude-task14-release-gaps.jsonl: identified missing static updater contract in current runner and cwd-dependent paths, documentation inaccuracies in updater prerequisites/commit proof/rollback/status, stale acceptance matrix. Remaining actual blockers: race-capable environment, exact Git/CI candidate, partial A0 and untested A1–C1, helper/controller pin discrepancy, missing approved AMD64/ARMv7 payloads, real ARM64 updater apply/rollback. No host C compiler found; no packages installed. Existing test from root PASS before changes.
- Task 15 Claude exit 0 in isolated task15-update-contract-review; changed only static updater test, local regression runner, CI workflow and updater contract documentation. Test paths anchored to __file__, existing assertions and marker retained, workflow dependencies included, actual updater limitations described. Independent ChatGPT validation: exact four-file diff reviewed, static test PASS from root/adapt//tmp (3/3), negative isolated test removing HTTP 410 protection detected expected assertion failure, complete local UI/ABI/source/static updater suite 9/9 PASS, workflow YAML parse and nine script path bindings PASS. Report /srv/projects/CSQTT-Core/journals/task15-local-regressions/report.json SHA256 aa15a0969146ba303ee8c483878300c0a137d34c53c7526ccb2f5e1d18ce50c8; all nine test log hashes independently verified. Claude identified possible stuck scheduled status on early updater precondition failure and rollback status when restore fails; runtime code not changed or exercised. Transcript journals/claude-task15-update-contract.jsonl.
- Task 16 Claude exit 0 in separate task16-acceptance-matrix-review; changed only acceptance matrix, preserving historic sections and actual A0–C1 gates, added 9/9 and previous 43 Go nonrace PASS/7 expected skips/vet/ARM64 cross-build evidence, race NOT TESTED and no remote CI claim. Independent diff/readback confirmed. Transcript journals/claude-task16-acceptance-matrix.jsonl. Integrated exact five reviewed files into combined-review-20261201; SHA256 workflow 5e8a905fcd797b334009bb260be8b1700f41af388ba79214db391112e325b619, updater contract 65739b03f034be894e219057b321c0124ddcd0da625899923e9900b1e40b8783, matrix b27a73f9c7cab43130673400442e17afe3834c597186a130115223aacb45aded, Python runner 05023637046b52d6c02c4cc68d18821109a99b4ca270f651fb6252836cac3f87, static updater test 434ad9152c2bbab93e660abdab52c480d4068d30dc71c71031fe38081fae7b39. Disk 2.1GiB available. No production code, runtime, pins, services, main, release or source publication changes. Next: targeted updater terminal-state failure regression/fix in isolated source candidate, then remaining full acceptance requirements; test independently. Claude edits; ChatGPT tests and integrates.

## 2026-12-03 — PROJECT_REENTRY_AUDIT
- Reconfirmed Debian/Ubuntu ARM64 scope, independent CSQTT and sing-box processes, original 2.5.3 functional reference, isolated Deploy defaults 47000/47002, ordered DIRECT/CSQTT/user routing, native Rule Sets and independent core/rule switches. Seven-tab layout retained; no implementation changes.
- Local Task89 integration review is accepted for offline functionality only (247 Go tests passed, 16 skipped; 34 independent targeted tests passed in the prior review). Release candidates and real lifecycle/interoperability acceptance remain outstanding. Existing safeguards and approvals remain unchanged.
- The default branch lacks AGENTS.md and does not contain the latest local revision. The successful 2026-11-26 Actions run 45796135833 is historical offline acceptance, not Task89 validation. This is a documentation-only continuation of the existing branch journal, not a release or source synchronization. Final Task90 remains the intended closing review.

## 2026-12-03 — CHATGPT_TASK90_DISPATCH
- Task90 final release-readiness audit dispatched to Claude on Stockholm; execution start verified. Task89 remains frozen. Scope: final R1–R14 evidence matrix, offline licensing/dependency/provenance and architecture review, release blockers and final report. No new features, unapproved builds, deployment, gate changes or source publication. Completion not yet established.

## 2026-12-04 — CHATGPT_TASK90_INDEPENDENT_REVIEW
- ACCEPT final readiness audit, not release acceptance. Both review packages 17/17 checksums; frozen Task89 514 files and exact manifest unchanged, earlier protected artifacts verified. Independent offline license outputs 5/5 byte-identical; license audit remains partial. Static integration contract independently reproduced 69 PASS/2 FAIL (server tree digest/reverse patch). Server source remains based on 2.5.0; release parity and actual lifecycle/interoperability remain unproven. R4/R5/R6/R10/R11/R12 unresolved; R7/R8 incomplete. T6 services unchanged and active. Stockholm root full, no writes there; both Amsterdam journals updated. NOT READY, no release, no production changes and no additional numbered task started.

## 2026-12-04 — CHATGPT_SERVER_253_SELECTIVE_PARITY_ADVICE
- Read official CSQTTR v2.5.3 release notes and checked frozen Task89 source: Small-UDP pin/bulk, refill credit preservation and safe participant IP import already present with targeted tests; dedicated Core instance and installer flags are adapted. Gooby does not require server changes. Recommend retaining adapted server and selectively porting only demonstrated essential gaps, not wholesale replacement. Full parity, release rebuild and operational acceptance are not established. No source, pins, gates or services changed; no new task dispatched.

## 2026-12-04 — OWNER_SERVER_RETAINED_FINAL_IMPLEMENTATION_DISPATCH
- Owner decision: keep adapted server 2.5.3-core9, no wholesale upstream replacement; original 2.5.3 client remains target. Consolidated final implementation continuation sent to Claude on Stockholm, receipt and processing verified. Scope includes targeted client integration, reproducible server/controller release preparation, source-aware integration contract and licensing evidence. Frozen Task89 and existing release/activation approvals, pins, isolation and live services preserved. No new numbered audit chain. Stockholm filesystem full, Claude reports ENOSPC transcript writes; assignment and both journals archived on Amsterdam. Completion not yet established.

## 2026-12-04 — CHATGPT_STOCKHOLM_DISK_CLEANUP
- Owner requested Stockholm disk cleanup. Removed unused regenerable npm, Go build and APT binary index caches (~940 MiB); root now has 429 MiB available (96% used), write test passed. Project trees, journals, lab images, evidence and browser environment preserved. Claude and Tailscale remained active. No code, gate or deployment changes. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_COMPLETION253_INDEPENDENT_REVIEW
- ACCEPT local implementation/preparation, not release acceptance. Verified both packages 53/53, revision 520/520, protected artifacts, exact file diff (6 added/6 modified/0 removed); server and panel unchanged. Independent static contract 73 PASS/1 FAIL (old server pins), model 6/6, targeted Gooby tests 2/2. Full suite author 249 PASS/0 FAIL/16 SKIP on repeat; independent full suite not repeated. Client pin still 2.5.0, release recipes inactive and unexecuted, actual candidate builds/pin changes, licensing and operational approval remain open. Live services and frozen Task89 unchanged. No new assignment. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_FINAL_CANDIDATE_BUILDS_DISPATCH
- Owner requested next assignment after local completion253-core9 acceptance. Dispatched actual candidate builds A1/A3 (preserved server Core9 for three architectures and original 2.5.3 ARM64 client) to Claude on Stockholm; receipt and processing verified. Sequential guarded T6 builds, reproducibility and provenance, proposals for new pins only. Existing approved/pin/lab/production constraints remain unchanged; A2/A4/A5 and operational admission remain separate. No publication or deployment. Amsterdam and Stockholm journals updated. Completion not yet established.

## 2026-12-04 — CHATGPT_FINAL_CANDIDATE_BUILDS_INDEPENDENT_REVIEW
- ACCEPT A1/A3 as reproducible build-only candidates. Both evidence packages 59/59 checksums; actual four A/B/release binary pairs and provenance verified, architectures correct, accepted source manifests unchanged. Independent proposal contract 74/74 PASS; no actual pin updates or candidate execution. Client requires glibc >=2.38; older Debian12/Ubuntu22.04 ABI incompatible. T6 health monitor restarted tailscaled during client-A, independently confirmed; client-B proceeded contrary to stop condition. All services currently active, other three PIDs unchanged. Require stricter resource/PID checks for subsequent work. A2/A4/A5, licensing A6 and separate operational admission A7 remain open. No publication or deployment. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_EXISTING_PANEL_CLARIFICATION
- Owner clarified existing web panel already on T6. Confirmed csqtt-core active/running PID 75130, NRestarts=0, executable /usr/local/libexec/csqtt-core/bin/csqtt-core-headless SHA256 08361eb519031a1904c3ac5122d34372a50159504b669815b391cd17bd0dbd39, listens on TCP 1061 and loopback 1062. No new UI development required; final controller build means packaging existing accepted UI with verified new kernel pins, then controlled acceptance/update. No changes or task dispatched.

## 2026-12-04 — CHATGPT_FINAL_INTEGRATION_A2_A4_A5_DISPATCH
- Owner requested next task after A1/A3 acceptance and confirmed existing T6 web panel must be retained. Dispatched isolated candidate pin integration A2/A4 and reproducible ARM64 controller build A5 to Claude; receipt and processing verified. Existing UI unchanged, accepted kernels reused, local package only. No live update, candidate execution, A7 admission change, deployment or publication. Prior Tailscale incident requires service PID/health checks and strict resource limits. Amsterdam and Stockholm journals updated. Completion not yet established.

## 2026-12-04 — CHATGPT_FINAL_INTEGRATION_INDEPENDENT_REVIEW
- ACCEPT A2/A4/A5 integrated local candidate, not operational/release acceptance. Independently verified evidence 42/42, bundle 22/22 (23 files), all five binary payloads, controller A/B byte-identical SHA 26c50bc60…, embedded existing panel exact and new pins present. Integrated source contract 74/74 PASS independently; author Go 249 PASS/0 FAIL/16 SKIP and negative tests 5/5, not independently repeated. Accepted sources and live services unchanged. A7 isolated lifecycle/interoperability/rollback and lab review, full fresh-host installation packaging (bundle relies on existing sing-box), CI and licensing remain open. No activation or publication. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_FINAL_PRACTICAL_ACCEPTANCE_A7_DISPATCH
- Owner requested next task after A2/A4/A5 acceptance. Dispatched consolidated practical acceptance A7, one-command fresh-host install packaging, and available licensing work to Claude on Stockholm; receipt and processing verified. Authorized only separate working revision and genuinely admitted isolated lab trials, no live or external deployment, publication, fabricated lab approval or production gate bypass. Preserve accepted cores/UI/artifacts, csqtt25 restriction and live services. T6 sequential guarded work with service PID/health checks and safe resource headroom. Report actual results or concrete lab/resource blockers; no additional broad audit. Amsterdam and Stockholm journals updated. Completion not yet established.

## 2026-12-04 — OWNER_MANUAL_ACCEPTANCE_REQUIRED_BEFORE_RELEASE
- Owner requires personal verification of practical operation and explicit permission before release publication. Automated/isolated acceptance and successful builds do not authorize release, public tag, artifact upload or activation of auto-release. Continue only previously authorized local/isolated A7 work; no live update without separate approval.

## 2026-12-04 — CHATGPT_A7_MEMORY_STATUS_CHECK
- Read-only check at owner request during active A7: T6 available RAM ~1218 MiB with A7 guest booted, swap 0, disk 14 GiB; unrelated VM retained. Guard threshold 600 MiB, A7 guest 768M/cap1000M. No recent OOM or STOP observed; all host service PIDs unchanged and active. Stockholm available RAM 1289 MiB/disk349 MiB. No changes or interruption; owner manual acceptance remains required before publication.

## 2026-12-04 — CHATGPT_A7_INDEPENDENT_REVIEW
- ACCEPT evidenced isolated ARM64 installation/UI/client/Sing-box tests, not full deployment/release acceptance. Evidence 126/126, bundle 26 files verified, accepted payloads unchanged; independent contracts 74/74 on both new revisions. Author fresh3 42 PASS, upg1 20 PASS, deferred tests 15 PASS. Review found installer ordinary/automatic rollback does not restore server packages to old pins, and --check writes installer state; fix before live update. Actual multiarch Deploy and VK/TURN tunnel untested, lab admission inactive, licensing and publication prerequisites open. T6 services unchanged; old VM overlays retained. No live update or publication. Owner personal verification and explicit permission mandatory. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_A7_TARGETED_FIXES_DISPATCH
- Owner requested next task. Dispatched targeted rollback/check corrections, component allowlist and trusted manifest verification, focused isolated regression tests, local bundle for owner's personal verification to Claude; receipt and processing verified. No live update, external deployment, gate changes or publication. Preserve accepted binaries/UI; actual Deploy/TURN and lab admission separately gated. Owner personal verification and explicit authorization mandatory before publication. Amsterdam and Stockholm journals updated. Completion not yet established.

## 2026-12-04 — CHATGPT_A7R2_REVIEW_FINAL_DECISION
- A7-R2 primary corrections conditionally accepted: evidence 23/23, bundle 25/25, independent contract 74/74, live read-only CHECK_OK; accepted binaries unchanged. Independent scratch validator reproduced acceptance of unknown snapshot state and extra row (both rc=0). Strict exact schema/allowlist validation and fixed managed restore targets required before live update. No live restore, installation, external deployment or publication. Owner manual verification and explicit authorization mandatory. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_A7R3_STRICT_ROLLBACK_DISPATCH
- Owner requested next task after A7-R2 conditional acceptance. Dispatched narrowly scoped strict rollback snapshot validation, fixed restore targets and rollback failure handling to Claude on Stockholm; receipt and processing verified. Focused offline regressions only, unchanged accepted payload. No live update, external deployment, gate changes, deletion of existing overlays or publication. Owner personal verification and explicit authorization mandatory before publication. Amsterdam and Stockholm journals updated. Completion not yet established.

## 2026-12-04 — CHATGPT_A7R3_LIMIT_INTERRUPTED_REVIEW
- Claude weekly limit interrupted A7-R3 after code and fixture tests. Draft installer fb9320a5… saved on T6, independent isolated unprivileged fixture rerun 49 PASS/0 FAIL. No new final revision/bundle or acceptance yet; finish packaging, targeted final review and read-only preflight. Existing binaries, panel, frozen revisions and live service state unchanged. No deployment/publication. Owner manual verification and explicit authorization remain required. Amsterdam and Stockholm journals updated.

## 2026-12-04 — CHATGPT_A7R3_FINAL_COMPLETION
- Owner requested independent completion after Claude limit. Completed local A7-R3 candidate: final installer 521c2198…, source manifest b2a37073… (542 files), bundle SHA256SUMS d243fb83e238b7d32bc0da9c31df9d0ed3bab0619b318fc87202bf35605c5323. Strict snapshot and restore validation, explicit PID=0 confirmation, safe stop before uninstall. Isolated fixture 54/54 PASS, contract 74/74, bundle 25/25, actual T6 read-only CHECK_OK with verified unchanged service/file state. Accepted kernels, controller and UI unchanged. No new guest trial due disk threshold; local candidate only, no live deployment, gate changes or publication. Actual multiarch Deploy/VK/TURN and licensing/CI remain open. Owner personal verification and explicit authorization mandatory before publication. Amsterdam/Stockholm journals and final source AGENTS updated.

## 2026-12-04 — CHATGPT_A7R3_T6_OWNER_AUTHORIZED_UPDATE
- Owner explicitly authorized T6 update. A7-R3 installed successfully rc0, core csqtt-client/2.5.3-candidate; prior snapshot 20261204T111347Z-593018 verified. All installed payload SHA pins match. Existing panel.env, systemd unit, sing-box, default route and IP rules unchanged; prior non-runtime data comparison passed. CSQTT expected PID 593241, all four services active and foreign service PIDs unchanged. Login HTTP200 local and over Tailscale. Real tunnel/Deploy not exercised. Await owner personal verification; no release, tag, publication or gate change. Amsterdam/Stockholm journals updated.

## 2026-12-04 — CHATGPT_DEPLOY_SERVICE_NAME_REVIEW
- Owner asked whether Deploy touches other CSQTT instances and whether service names collide. Read-only inspected installed controller exact embedded deploy script SHA 1905bfc00be7c963e3dd16948112cd5986a16990f4ae79c033a08519bd9bb9f6; manager selects core/systemd, service csqtt-core.service distinct from upstream csqtt.service and csqtt25.service. Same name as local T6 panel, so Deploy must target separate server; core_preflight/core_uninstall_preflight refuse a same-name unit without expected Core server executable path. Actual custom CSQTTR unit on unspecified target not checked. Core uses own paths/TUN/tag/ports 47000 UDP/47002 TCP; side csqtt25 remains blocked due shared policy routing, never automatically removed. Current production approved=false and lab admission false, so remote operations remain disabled. No deployment, changes or publication.

## 2026-12-04 — CHATGPT_AMSTERDAM_THREE_INSTANCE_COEXISTENCE_REVIEW
- Owner requested actual Amsterdam CSQTT 2.5.0 / CSQTTR 2.5.3 coexistence check. Read-only inspection: csqtt.service PID48347 active/0 restarts, exe /usr/local/bin/csqtt SHA 5bdb078e0907ff653e69c21794c51f880b1af65e1905c0f8de3daf8678239066, UDP45000/TCP45002/local TCP45004, /etc/csqtt, csqtt1 10.66.67.1/24, firewall CSQTT_MANAGED. csqtt25.service PID53166 active/0 restarts, exe /usr/local/lib/csqtt25/csqtt25 SHA d693305948209ef3631a96395728d35efbceaf6cda1e8eb1bf2ead9dce652aaf, UDP46000/TCP46002/local TCP46004, /etc/csqtt25, csqtt25 10.66.68.1/24, CSQTT25_MANAGED. Version labels from owner, not independently executed. Core service/path/interface absent; 47000/47002/47004 no listeners; 47004 is not a verified Core listener requirement. Forwarding enabled, no active TPROXY policy rules/table at time of check. Core9 actual accepted AMD64 pin matches; source proxy_route.rs uses table/priority30003 mark0x7534/0x7534, distinct from stock30001/0x7531 and side30002/0x7532 by design, so installer core_preflight blanket csqtt25 prohibition still present with outdated rationale. Do NOT remove until actual isolation verified. Additional concrete latent overlap: Core9 tproxy_status_path uses /tmp/csqtt-tproxy-<runtime_id>.sock (runtime counter starts1), installed csqtt binary contains same prefix, both current services PrivateTmp=no and Core unit no PrivateTmp or TMPDIR; no such current sockets. Core TPROXY base10666 + runtime_id modulo50000 has overlapping possible ports with other instances; retry alone not full isolation. Shared LE HTTP80 and certificate lineage also require coordination; no listener80 at check. Recommendation: namespace Core runtime socket paths, ensure nonoverlapping/safely allocated internal proxy listeners, review all firewall/route/cleanup/LE ownership and test coexistence before removing side ban; do not touch working upstream instances. Current production Deploy approved=false, no real install on Amsterdam. No changes to either service, no gate changes or publication.

## 2026-12-04 — CHATGPT_CODEX_ISOLATION_INTERRUPTED_REVIEW
- Owner reported Codex limit. Found saved independent working export T6 /srv/build/csqtt-core/src/core9-isolation-20261204, actual tree digest b8ac3e70e7add7f4a41c058321cf1bc91e286c32daef3014c9d9cfd660213713. A7-R3 base unchanged b2a37073038d63435f51169f4d77008c8e9037803cfebef409e152d1cc43b29b. Diff 7 modified (AGENTS, check.go, Deploy script, core_instance.rs, main.rs, proxy_route.rs, tproxy.rs), 6 added (runtime_isolation.rs and 5 evidence files), 0 removed. Source draft: private /run/csqtt-core-server, exclusive lock, unique socket directories, safer cleanup, OS-assigned TCP port held while binding UDP, remove SO_REUSEADDR on transparent listener, port communicated in status; strict effective ExecStart/directory ownership, per-Core ACME directories, HTTP80 busy deferral, exact firewall rules and route ownership, force Core no-nat. Needs complete review and runtime validation. Existing csqtt25 ban preserved with updated explanation, approved=false/labAdmissionReviewed=false unchanged.
- Author runtime isolation component tests 3/3 pass. First shell fixture log 13 pass/1 syntax fail; current syntax repaired. Independently reran extracted shell functions in unshare -n (no real service/network mutations): 14 PASS/0 FAIL rc0, log /var/tmp/core9-isolation-review-V9kD6k/shell-fixtures.log SHA 0aa37b15e76311eca09ae30a1d78d0585168b190919abba64ba7f0380cc59bc8. First Rust test metadata check failed: missing CARGO_PKG_VERSION in direct rustc env, unresolved super::tproxy_port after function removal; stale import still exists line2326 in current draft. No successful full typecheck, Rust builds, updated pins/controller, final bundle, actual three-instance trial or complete acceptance. Existing production artifacts unchanged. Next: finish typecheck/test repairs, verify route/cleanup/ACME and socket lifecycle, targeted regressions, necessary reproducible builds and pins, isolated coexistence trials with real originals before considering removal of ban. Do not waive gates or disk guard. T6 7.1 GiB disk/1747 MiB available RAM; live PIDs 593241/26098/1041/500136 unchanged active. Amsterdam original PIDs48347/53166 active NRestarts0, binary hashes and 45000/45002/45004 and 46000/46002/46004 unchanged. No source modifications by reviewer, no deployment, publication, or new build. Owner manual verification and explicit authorization required before publication.

## 2026-12-04 — CHATGPT_CORE9_ISOLATION_CONTINUATION
- Owner requested independent continuation after Codex limit. New source-only revision core9-isolation-review-20261204, manifest 4460d4a5…; base/draft preserved. Fixed Rust typecheck (rc0), exact process/unit ownership, fail-closed runtime checks, no Docker cleanup in systemd-only Core, precise routing conflict/cleanup safeguards, CLI/WEB restart protection. 28/28 focused tests PASS. Old integration contract 70 PASS/4 FAIL due changed source/installer and historical reverse patch digests; no approval or pin falsification. No new binaries or true coexistence trial; disk below VM start threshold. Original Amsterdam and T6 services unchanged. Evidence verified in Amsterdam; no gate changes, deployment or publication. Owner manual verification and explicit authorization mandatory.

## 2026-12-04 — CHATGPT_T6_AUTHORIZED_OBSOLETE_OVERLAY_CLEANUP
- Owner authorized T6 disk cleanup. Deleted only obsolete inactive A7 fresh1/fresh2 overlays after checking descriptors and known backing dependencies. Recovered 2.42 GiB, available 7.0 -> 9.5 GiB. Retained all accepted artifacts, evidence, current rollback backup, successful lab overlays and unrelated running VM. All four live service PIDs unchanged and active. Evidence/rollback checksums verified. Amsterdam and Stockholm journals updated. No builds, guest launch, gate changes, deployment or publication. Actual lab admission still required; owner manual verification and explicit authorization before publication mandatory.

## 2026-12-04 — CHATGPT_CORE10_BUILDPREP
- Continued after owner-authorized disk cleanup. Prepared source-only core10-isolation-buildprep-20261204, manifest f8e1555e…, candidate Rust tree 404f970a…, reversible patch e4987c02…; Core10 label distinct from installed Core9. Source checks 19/19, unchanged base contract 74/74, bounded Rust typecheck rc0. Old accepted pins retained; no fabricated new binaries. Exact Amsterdam AMD64 binaries and existing ARM64 fixtures staged on T6, no credentials/config/DB copied. Build admission refused (RAM1725MiB, disk9.4GiB; planned cap1800M +600M reserve requires2400MiB). Unrelated VM untouched, no heavy build, no lab activation, gate change, live update or publication. Both Amsterdam originals and T6 services unchanged. Evidence and journals verified. Owner personal verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_CORE10_ARM64_BUILD_A_START
- Owner requested continuation. Verified Core10 source/resource preflight, started actual guarded clean ARM64 candidate A on T6 (csqtt-core10-arm64-a.service, separate output/work, offline locked dependencies, MemoryMax1800M, 600MiB/6GiB reserve, exact service PID checks, private network, read-only source). Active build, no completed artifact yet. Other builds, pins and real coexistence trials remain pending. No live update, gate change or publication. Amsterdam/Stockholm journals updated; owner manual verification and explicit authorization mandatory.

## 2026-12-04 — CHATGPT_CORE10_ARM64_BUILD_A_ACCEPTED
- Verified successful first Core10 ARM64 build A, rc0, 11053560 bytes, SHA3e95b5c31aa5f27876407c67615b3864256d073a8c6bfe9cec9e5133f46d6424, static AArch64 ELF, exact candidate provenance/tree/version and unchanged source. Resource guard passed min RAM1869MiB, max41.615C; live services unchanged. Single-build acceptance only; build B and remaining architectures/controller/real coexistence trials pending. No deployment, gate change or publication. Amsterdam/Stockholm journals updated; owner manual verification and explicit authorization mandatory.

## 2026-12-04 — CHATGPT_CORE10_REMAINING_BUILD_SEQUENCE_START
- Owner requested continuation. Reverified accepted ARM64 A artifact SHA3e95b5c31aa5f27876407c67615b3864256d073a8c6bfe9cec9e5133f46d6424, source manifest f8e1555e84b436c183cd394ddffb63a42921838ade94296067fd14aa59702ab2, preflight RAM2939MiB/disk9.4GiB/temp37C. Started sequential build-only unit csqtt-core10-remaining-builds.service PID605196 invocation 6e870cc4c65f4d0e95f49684331aac74, output /srv/build/csqtt-core/core10-build-remaining-20261204. Plan arm64-B, amd64-A/B, armv7-A/B, no concurrent builds. Same frozen source/toolchain and locked offline dependencies; thin LTO/4 codegen units on all architectures (AMD64 intentionally uses bounded thin rather than historical fat LTO); preserve same ARM64 work/HOME paths for A/B, previous work remnants moved not deleted, clean target directories. Compare each B with corresponding A binary and provenance byte-for-byte, verify actual size/hash/version/tree, stop sequence at first failure. Hard cap1800MiB/High1600MiB, no swap, one job/CPU7, private network, source/prep/first artifact read-only, per-stage 2400s max, exact active PID/restart guard every3s, reserve600MiB/6GiB and <=85C. Observed active arm64-B compilation, no newly completed builds yet. status.json records stage/results. No pin changes, controller builds, gate changes, runtime trials, deployment or publication. Owner manual verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_CORE10_BUILD_PROGRESS_3_OF_6
- Owner requested status check. Core10 sequential unit PID605196 active, arm64-B and amd64-A completed exit0. Independently cmp ARM64 A/B binaries and provenance byte-identical; SHA3e95b5c31aa5f27876407c67615b3864256d073a8c6bfe9cec9e5133f46d6424, 11053560 bytes. AMD64 A static ELF x86-64, SHA bcd8c5e052e5bae4f09f1c67fe37cd1c6c5cbe5ec973d4e6e5352cc605c6b8fc, 12652120 bytes; provenance matches exact Core10 tree. B compiling final csqtt crate as of 13:29:58 UTC, ARMv7 A/B pending. Total completed 3/6. Resource guards intact, highest observed44.384C, current available2226MiB, disk8.8GiB. Four live services active unchanged PIDs593241/26098/1041/500136, zero restarts. No pins/controller update, lab acceptance, deployment or publication. Owner manual verification and explicit authorization mandatory.

## 2026-12-04 — CHATGPT_CORE10_BUILD_PROGRESS_5_OF_6
- Owner requested status check. Sequential unit PID605196 active, 5/6 builds completed. AMD64 B rc0, independently compared A/B binary and provenance byte-identical; SHA bcd8c5e052e5bae4f09f1c67fe37cd1c6c5cbe5ec973d4e6e5352cc605c6b8fc, 12652120 bytes. ARMv7 A rc0, verified ELF32 ARM EABI5 hard-float static and exact Core10 provenance, SHA539a33ebe2099eff6a5ce088968e5583838127995a3b85a6d710106331fc397d, 10006120 bytes. ARMv7 B compiling dependencies at 13:51:46 UTC, not yet complete. ARM64 and AMD64 reproducibility proven, no new errors. Guard peak1529409536 bytes, maximum observed44.384C; host available2684MiB and 9.2GiB disk. All four live services unchanged active PIDs593241/26098/1041/500136, NRestarts0. No controller/pin changes, real coexistence acceptance, deployment or publication. Owner manual verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_CORE10_ALL_SIX_BUILDS_ACCEPTED
- Owner requested status check. Sequential guarded unit completed rc0, final ARMv7 B 14:03:50 UTC, status all five remaining builds passed; total 6/6. Independently verified all three A/B binaries AND provenance files byte-identical with cmp; ELF architecture/static linkage, exact embedded Core10 version, sizes/hashes, exact Rust source tree 404f970a263bf65c0ace559cf86f860cb0a1470f10976129948d1047004a8e89 and ports47000/47002. ARM64 11053560 bytes SHA3e95b5c31aa5f27876407c67615b3864256d073a8c6bfe9cec9e5133f46d6424, AMD64 12652120 bytes SHAbcd8c5e052e5bae4f09f1c67fe37cd1c6c5cbe5ec973d4e6e5352cc605c6b8fc, ARMv7 10006120 bytes SHA539a33ebe2099eff6a5ce088968e5583838127995a3b85a6d710106331fc397d (ELF32 EABI5 hard float). All thin LTO/4 CGUs. Outputs T6 /srv/build/csqtt-core/core10-build-arm64-A-20261204/out and /srv/build/csqtt-core/core10-build-remaining-20261204/{arm64-B,amd64-A,amd64-B,armv7-A,armv7-B}/out. Source manifest f8e1555e… reverified unchanged. Minimum available RAM1869MiB across six, maximum44.384C, min disk9305620480 bytes; guard limits intact. Current T6 available2948MiB, disk9.3GiB. Four live services active unchanged PIDs593241/26098/1041/500136, zero restarts; live controller SHA26c50bc6… unchanged. Accepted reproducible build-only artifacts, not runtime acceptance. Next integrate Core10 version and actual pins/provenance/installer digest in separate controller revision, update reversible contract, build/test controller, then reviewed isolated three-instance lab. Existing csqtt25 prohibition and approval/admission gates retained. No live update, remote deployment or publication. Owner manual verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_CORE10_CONTROLLER_INTEGRATION_BUILD_START
- Owner requested execution of remaining steps after all 6 Rust builds accepted. Created separate /srv/build/csqtt-core/src/core10-integrated-20261204, 563 files, manifest aed79dcf83da159dc04f7c9f048639a6bb991d9a7e06e8c01d230a52ae48b1c2. Verified prior buildprep manifest and actual A/B binaries/provenance; synchronized Core10 version, installer digest383d1b4a7d11696f11231ed92f421258403df22ad252407786667a1a9c347e71 and all three actual server sizes/hashes in Go pins, replaced active provenance records, retained historical candidate manifests. Updated version-specific tests (Core9 upgrade, Core10 current, Core11 newer). Added exact reverse isolation patch step and strict Core10 tree provenance to static contract, explicitly checked historical lab pins cannot admit Core10. Static integration 77/77 PASS. Server Rust tree, client and panel unchanged; old lab code/pins, production approved=false, labAdmissionReviewed=false and csqtt25 refusal unchanged. No deployment approval inferred from build provenance.
- Reconstructed controller staging via prior pinned LaLune e4a6d08b recipe in /srv/build/csqtt-core/core10-integration-20261204/stage, manifest 577a0a7120e472c67a859439972e40ec016626ad84df5aa8809924df2c0bedff, cached Go dependencies manifest662ccc2a9fa07db235c21fa9d54fea956eddcc23c091fa8ea6fd53a915d9a072 verified. Staged UI byte-identical. Copied actual three server packages into local fixtures, verified hashes. Started guarded build-only unit csqtt-core10-controller-build.service PID640205 invocation6548488bf72c4d1c927680613855b18d, runner build-controller.py, build/status.json under integration directory. Plan separate fresh-cache A/B static ARM64 Go builds, Go vet, compile controller/Libs/DeployManager test binaries, compare binary+buildinfo, verify embedded panel/installer/pins and source manifests. Go1.26.10, offline, CGO=0 trimpath, 1 job CPU7, MemoryMax1200M/High1000M/no swap, PrivateNetwork, readonly staged source/toolchain/cache, exact live service PIDs/restarts/resource guard every3s, reserve600MiB/6GiB. Actual initial go mod verify passed and controller A compiling; no new compiled controller or runtime test result yet. Test binaries will need isolated non-root execution with actual server packages fixture for TestCoreServerBuiltPackages, then bundle repin and installer tests. Lab admission remains separate unresolved prerequisite for practical three-instance deployment; no gate bypass. No live update, external deployment or release; owner personal verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_VK_LOGIN_UI_DIAGNOSIS
- Owner reported VK login button shows start notification but no browser. Read installed A7R3 panel source and verified exact embedded panel in live controller (count1); /vk/login returns LoginVK bool, which starts fetcher channel and unconditionally returns true; guarded EnsureVKTokenFetcher in staged LaLune rejects unapproved fetcher digest. Existing Tunnel UI has explicit reserve browser OAuth/import and validate controls. Explained local manual workflow and warned owner not to share token/redirect, review requested scopes. Actual OAuth flow not exercised, no token/config read or changes, no live restart. Recommended future UX correction: main login must not report false success; browser-based supported flow with explicit permissions and secure credential handling, retain unapproved-component guard. Also observed Core10 controller build A/B status identical, SHA dd4792314945facd4612d88552de5a35e254bc0835db4ca5bd97bceb2a0c8c68 bytes18376020; runtime tests still pending, not independently accepted in this diagnostic turn. No publication or gate change.

## 2026-12-04 — CHATGPT_VK_BROWSER_LOGIN_FIX
- Owner authorized fixing VK login after diagnosis. Separate sources /srv/build/csqtt-core/src/a7r3-vk-browser-fix-20261204 manifest c50d73fd8bb597e02efa1d8ac9afa623bae8f48b0c4c54d9c99b2fe98f53935f and /srv/build/csqtt-core/src/core10-vk-browser-fix-20261204 manifest 58787d3bd8f5975a48d553ee3a54c6cd6ded511738dba012d078a8e497dcb5df. Identical panel SHA6749d95c9d39ae453e2c1aebd5549c72156fcd7d52d4f4396f96ca0548f2926c and backend patch. Main VK button synchronously opens existing OAuth in user browser noopener/noreferrer; inline import directly under row, direct link fallback, manual input/cancel, clear on success/cancel, truthful local token presence only, no claim of external validation, generic errors without token text. No expanded OAuth scopes. Legacy POST /vk/login returns HTTP409 ok:false without invoking fetcher, existing fetcher protection remains. Added actual Go endpoint test, not yet executed. Node offline UI fixture 11/11 PASS in both revisions, panel contract and HTTP method contract PASS, integration contract PASS (A7R3 74, Core10 77); updated obsolete visual text assertion, no changes to server/client pins. Real OAuth login not performed, no account credentials read or changed.
- To fix live UI without introducing unaccepted Core10, started separate Core9 A7R3 hotfix build-only A/B and test compilation on T6 via csqtt-vk-browser-fix-build.service PID646323, invocation0e89e17e99554f24bd58c198e04b836f. Workspace /srv/build/csqtt-core/vk-browser-fix-20261204, staged manifest f256e0eeaa185ede2a21c5471ddf65632420406dcaa13b44f22650ccee477e9d; same pinned LaLune reconstruction and offline Go toolchain; 1200MiB cap, resource/foreign PID guard, readonly inputs, no live changes. Initial A active, go mod verify stage. Need accept build/test and repin A7R3 installer bundle before controlled update. Core10 A/B previous build dd479231… completed but predates VK fix; new Core10 source must be rebuilt before release. All production/lab gates and original server binaries preserved. No live update or publication. Owner manual verification and explicit authorization mandatory for publication.

## 2026-12-04 — CHATGPT_VK_BROWSER_HOTFIX_ACCEPTED
- Owner requested verification. A7R3 VK hotfix controller A/B completed rc0, independently cmp identical static ARM64 ELF, SHA ff7d68396affbc9153771fa17751fdb9b7b43209c56ec10604031505f135d2c1 size18374203. Source manifest c50d73fd… unchanged; fixed panel and original Core9 Deploy installer embedded exactly once. Go vet PASS. In isolated non-root systemd tests actual new endpoint TestVKHeadlessLoginRefusesFetcher PASS (HTTP409), controller 250 PASS/0 FAIL/16 SKIP, Libs 32 PASS/0 FAIL. DeployManager initial DynamicUser run 124 PASS/21 FAIL/9 SKIP with local OpenSSH SFTP handshake failures; module source byte-identical to A7R3. Same binary rerun as existing nobody: nogroup, PrivateNetwork/PrivateTmp/ProtectSystem strict and readonly fixtures, 145 PASS/0 FAIL/9 SKIP, including real three pinned packages validation. Retained both logs. Initial targeted systemd invocation needed /usr/bin/env for bind-mounted executable. Real OAuth/account validity still untested; no credentials accessed.
- Prepared separate verified local bundle /srv/build/csqtt-core/vk-browser-fix-20261204/bundle/csqtt-core-a7r3-vkfix-arm64, trusted SHA256SUMS 1a2fa7e7b2a0e161ce08996da89762b1708ba9459eadeae9f1ac10f49c28839c, 25/25 hashes, 19/19 payload manifest, installer SHA44e08b07c6a0fdc49d7351b7036b602779f6580508774a9b111dac09745e69c3. Installer exactly old A7R3 except controller size/hash. Client, all server packages, Deploy script and gates unchanged. Initial manifest used ./ prefix and correctly refused self-verification; normalized to expected relative paths, strict verification PASS. Real T6 read-only installer --check with trusted digest CHECK_OK; live controller hash and all four service PIDs unchanged, NRestarts0; disk8.9GiB. No live installation yet (status-check request); next controlled update when owner authorizes. Existing Core10 candidate must incorporate VK fix before further release. No external deployment or publication. Owner manual verification and explicit authorization mandatory before publication.

## 2026-12-04 — CHATGPT_VK_HOTFIX_T6_OWNER_AUTHORIZED_UPDATE
- Owner explicitly authorized installation. Verified trusted bundle SHA256SUMS 1a2fa7e7b2a0e161ce08996da89762b1708ba9459eadeae9f1ac10f49c28839c, CHECK_OK, no running CSQTT tunnel child; installed A7R3 VK browser hotfix on T6 14:57:46–14:58:03 UTC, INSTALL_OK rc0. New controller SHA ff7d68396affbc9153771fa17751fdb9b7b43209c56ec10604031505f135d2c1, verified exact corrected panel embedded. Snapshot 20261204T145746Z-664580 (147M), all checksums verified. Rollback from hotfix bundle: ./install-csqtt-core.sh --rollback 20261204T145746Z-664580 (not executed). Evidence /srv/build/csqtt-core/vk-browser-fix-20261204/live-update-20261204; private hashes/paths remain local. Panel login HTTP200 localhost and Amsterdam Tailscale http://100.98.198.125:1061/. New service MainPID664836, active NRestarts0; hydraroute-core26098, m-ui1041, tailscaled500136 unchanged active NRestarts0. Client, sing-box, all Core9 server packages, unit, panel.env, default route and ip rules byte-identical; zero missing prior depth3 files. Amsterdam csqtt48347/csqtt25 53166 unchanged active NRestarts0. No external Deploy, Core10 installation, gate change or publication. Owner must refresh browser and verify actual VK OAuth account flow; real login and external token validity not tested. Owner personal verification and explicit authorization remain required before publication.

## 2026-12-04 — CHATGPT_VK_HOTFIX_R3S_OWNER_AUTHORIZED_UPDATE
- Owner requested same update on R3S. Initial host aarch64 Debian13, older controller SHA6d22e934… and original client2.5.0 SHA3c76a432…, no Core server packages; sing-box1.14.4 and unit already pinned. Transferred verified A7R3 VK hotfix bundle from T6 via Amsterdam Tailscale relay; first transfer tool timeout but all 25/25 files and trusted digest1a2fa7e7b2a0e161ce08996da89762b1708ba9459eadeae9f1ac10f49c28839c independently verified on R3S before execution. CHECK_OK. Explained update includes client2.5.3 and local Core9 server assets. No active CSQTT tunnel child. Actual update 15:02:21–15:02:43 UTC INSTALL_OK. Snapshot20261204T150222Z-307608 (100M), checksums verified, prior controller/client/sing-box/unit present and prior server assets absent; rollback ./install-csqtt-core.sh --rollback 20261204T150222Z-307608 from transferred bundle (not executed). Live controller ff7d68396affbc9153771fa17751fdb9b7b43209c56ec10604031505f135d2c1 matches T6, fixed panel embedded exact, client4880177f… (2.5.3), all three Core9 packages correct pins. Unit, panel.env, sing-box, default route/ip rules unchanged; zero missing prior depth3 files. Other service state before/after byte-identical including existing m-ui-tailnet-access NRestarts1 (not caused by update). CSQTT new PID307847, hydraroute1359, login1318, m-ui1184, tailnet-access1507, tailscaled1193 active. Local and Amsterdam Tailscale login HTTP200 http://100.70.73.57:1061/. R3S available1252MiB, disk14GiB. Amsterdam csqtt48347/csqtt25 53166 unchanged active. Evidence local /srv/build/csqtt-core/vk-browser-fix-20261204/live-update-r3s-20261204; private hashes/paths not exported. No Core10 deployment, no gate change, no publication. Actual VK login and tunnel operation remain owner verification tasks. Explicit owner authorization required for release.

## 2026-12-04 — CHATGPT_VK_REMOTE_BROWSER_DESIGN_DISCUSSION
- Owner asked whether VK sign-in browser could run on NanoPi and display inside CSQTT panel. Discussed feasibility of isolated temporary Chromium + Xvfb/VNC + noVNC modal, not a direct VK iframe. Security caveat: remote browser is controlled by NanoPi, so conventional external user browser remains preferred; any optional remote mode needs authenticated encrypted access, non-root sandbox, no credential/keystroke recording, session isolation/cleanup, resource limits, and verified VK-supported OAuth flow. No claim of provider compatibility or automatic token acquisition, no implementation/install or configuration change authorized in this question. T6 preferred first for resource trial, R3S production protected. No release/gate changes.

## 2026-12-04 — CHATGPT_VK_OAUTH_SILENT_TOKEN_OWNER_TEST
- Owner tested live browser login and screenshot shows VK OAuth blank redirect with payload type silent_token rather than expected access_token. Existing import explicitly rejects silent_token; browser opening fix works as navigation but actual authorization remains unaccepted. Do not copy/share redirect or extract credential payload. Recommended reviewing supported VK ID OAuth authorization-code/PKCE flow with registered application and permitted scopes; compatibility with required Calls API not yet established. Remote browser alone does not resolve protocol mismatch. No credentials accessed, no changes or deployment in this turn.

## 2026-12-04 — CHATGPT_VK_SUPPORTED_OAUTH_REVIEW
- Reviewed public official VKCOM/vkid-web-sdk README and auth.ts: OAuth2.1 authorization-code exchange supported. Read local staged vk_api.go: current client needs calls.start and calls.forceFinish with Bearer access_token. No official confirmation found that ordinary registered VK ID web-app tokens authorize these methods. Owner screenshot silent_token is not accepted by existing importer. Remote browser alone does not solve permissions/protocol. Recommended registered application with permitted scopes and documented callback flow, verifying provider authorization before implementing. No live token exchange, no account credential access, no software changes. T6 controller active PID664836 NRestarts0.

## 2026-12-04 — CHATGPT_VK_HISTORICAL_FETCHER_REVIEW
- Owner recalled earlier working authorization. Verified historical Amsterdam detailed journal entries: Nov6 CI Build pinned original Go Linux ARM64 SUCCESS included VK Token Fetcher build/packaging; Nov23 audit explicitly without live VK login; Dec1 CLAUDE_TASK68_CLIENT_INTEGRITY disabled automatic unpinned VK fetcher while retaining manual import. Prior Nov21 original ELF real VK hash validation PASS used existing secret, not proof of interactive login. Earlier automatic fetcher implementation confirmed; historical successful real interactive account login not established from inspected records. Recommend review provenance and permitted provider authorization flow of old component before considering reuse; do not remove integrity checks. No credentials accessed, code or service changes, no release.

## 2026-12-04 — CHATGPT_VK_FETCHER_RESTORATION_SOURCE_REVIEW
- Owner requested restoration. Read preserved LaLune source at pinned e4a6d08b63aef6025bf8ad8f77da660ea552e04b on T6, Core/LaLuneTokenFetcher/{Playwright,Libs/LaLuneTokenFetcher.Core}. Confirmed Playwright .NET8/Microsoft.Playwright1.47.0, persistent browser profile, explicit silent-token recognition and subsequent OAuth retry, eventual access-token redirect parsing. This explains why a single external browser visit does not replicate old flow. VkAuthConstants explicitly identifies client as VK's official Android application, not this project's registered OAuth client; provider permission for that use not established. Do not restore third-party app identity/token-capture flow unchanged or disable integrity guard. No saved fetcher ZIP found in searched T6 build tree (maxdepth6). Official VK ID SDK supports registered app OAuth2.1; registered app ID/redirect and Calls permissions still missing. No credentials read, source/binary or service changes. Preserve historical source; no new token obtained, no deployment or release. T6 services active unchanged. Next supported path: confirm project-owned app permissions and callback, then implement/test secure authorization with explicit consent and no credential logging.

## 2026-12-04 — CHATGPT_LALUNE_OWNER_ARCHIVE_REVIEW
- Owner supplied LaLune-26.09.16.19.15(6).zip; inspected actual archive locally, 166 entries. This version differs from preserved later Playwright implementation: Linux native C GTK/WebKitGTK helper and .NET8 wrapper, Windows WebView2, Android WebView. Linux README documents 500x700 window, five-minute timeout, URL monitoring and token output; source finishes on blank redirect even when access_token absent, no silent_token handling in Linux helper. Original client identity and broad scope unchanged from later source. README/source log redirect URLs and output token, so unsafe to reuse logging unchanged. Architecture can inform isolated browser UI but supported authorization and app permissions remain unverified. No archive executed, no credentials handled, no deployment or source modification.

## 2026-12-04 — CHATGPT_LALUNE_NATIVE_BROWSER_PREPARATION
- Owner requested porting working LaLune authorization. Reopened exact owner archive LaLune-26.09.16.19.15(6).zip and verified Linux C GTK/WebKitGTK helper and C# wrapper. This helper terminates on blank redirect even without access_token, logs full URLs and outputs token; it is not evidence that current silent_token response can be completed. Earlier pinned Playwright variant has different flow and uses VK official Android application identity; provider authorization for CSQTT not established. T6 package inventory found none of queried GTK/WebKitGTK/Xvfb/noVNC/Chromium packages installed. No original token-capture code or third-party OAuth client identity restored. Prepared separate credential-free Go lifecycle prototype /srv/build/csqtt-core/vk-native-window-prep-20261204, based on five-minute session and cancellation semantics, single active session, expiry, terminal states, stale/replay refusal. Offline isolated Go tests 4/4 PASS, SHA256SUMS digest 3c05803ea399dceced25e4fcfba3a69119029c1da887dcc0e908d440560c4291. Prototype not connected to panel, does not launch a browser or obtain credentials; actual authorized VK callback and Calls permissions unresolved. No package installation, production changes, live login or release. T6 services unchanged.

## 2026-12-04 — CHATGPT_VK_BROWSER_LAB_DEPENDENCY_REVIEW
- Owner requested continuation. Reverified credential-free lifecycle prototype checksums (5/5). Read-only T6 package inventory confirms browser/display stack absent. APT simulation of GTK/WebKitGTK GI + Xvfb/x11vnc/noVNC/websockify reports 233 new packages, no removals/upgrades; minimal WebKitGTK runtime + Xvfb/x11vnc 184 new; Chromium + Xvfb/x11vnc/noVNC/websockify 165 new, no removals/upgrades. Last two plans saved in /srv/build/csqtt-core/vk-native-window-prep-20261204/{chromium,webkit-minimal}-package-plan.txt. QEMU tools and Debian ARM64 base available; no existing cached browser identified in searched directories. Available T6 RAM2943MiB disk8.7GiB; all four services active and unchanged. Browser lab not launched and packages not installed: adding a substantial stack alone cannot fix the unresolved supported OAuth/Calls authorization. Recommend separate disposable browser lab only after authorized application/redirect and Calls permissions are established; do not copy old third-party identity or credential logging. No credentials accessed, live changes or release.

## 2026-12-04 — CHATGPT_LALUNE_CURRENT_GO_FETCHER_REVIEW
- Owner requested implementation after proposing review of current LaLune. Public repository main verified 7fcf434e67b9df3d102c68a8d587f56eb55e1155 dated 2026-12-04T15:19:22Z; GitHub latest release 1.0.1-d36ccc9 published 2026-12-04T12:52:32Z. Read exact pinned Core/TokenFetcher README, go.mod, fetcher.go, browser.go and token.go via GitHub. Current Go 1.22+ playwright-go v0.6401.0 utility replaces .NET implementation; existing tests are offline, build targets documented amd64, persistent Chromium profile and silent-token handling retained; atomic token file storage. README documents driver ~135MB and browser ~680MB; automatic downloads require additional provenance review. Current component still explicitly uses VK official Android app identity and broad scope rather than CSQTT registered client; provider permission for use and actual Calls access not established. Cannot claim supported real login or restore unmodified third-party token acquisition. No browser launched, credentials accessed, component installed, live code changed or release published. Next prerequisite is authorized OAuth application with appropriate Calls access. Historical source and existing lifecycle prep retained.

## 2026-12-04 — CHATGPT_VKID_AUTHORIZED_OAUTH_MODULE
- Owner requested same authorization mechanism as current LaLune. Added standalone Go registered VK ID authorization-code/PKCE candidate module adapt/vkid-oauth in separate T6 revision /srv/build/csqtt-core/src/core10-vkid-oauth-20261204. Source manifest SHA256 7af074af21741e5de473318915a0e9f490a174bbe25c6f18bfaf44bdd00be566, evidence /srv/build/csqtt-core/vkid-oauth-20261204. Implemented configurable registered client ID and exact HTTPS callback, explicit scope, cryptographic state and verifier, owner-bound five-minute single session, cancellation, single-use callback, fixed VK ID HTTPS exchange endpoint, no redirects/proxy inheritance, bounded response, redacted errors, state validation. Official VKCOM/vkid-web-sdk auth.ts and README used as protocol reference. Synthetic transport tests 14 PASS including subtests, go vet PASS, integration contract PASS; independent diff shows only new module. No default third-party client identity, browser interception, token capture, credential logging, live token promotion or network calls. This is not a port of LaLune's restricted third-party implicit flow; browser window and authenticated panel callback not wired, actual VK ID/Calls compatibility unresolved. Need owner's registered APP_ID, approved redirect and scope, and confirmation of Calls access. T6 services unchanged; no production installation/release.

## 2026-12-04 — CHATGPT_TASK67_TASK68_VK_REGRESSION_AUDIT
- Owner requested root-cause investigation, not additional speculative modules. Read actual current T6 staged vktoken.go: EnsureVKTokenFetcher unconditionally refuses because component has no approved checksum. No fetcher executable/archive found in inspected T6 build/live directories. Read preserved Stockholm task67-review-fixes and task68-client-integrity exact source comparison: adapt/apply-csqtt-core-250-supervisor-gate.py replaced both EnsureVKTokenFetcher and runFetcherWithFallback with refusal, and made verification unconditional even for installed component. Task68 REVIEW explicitly calls this intentional feature loss. Older task67 .github/workflows/build-original-linux-arm64.yml actually builds self-contained .NET linux-arm64 fetcher, packages LaLuneTokenFetcher_Linux_ARM64.zip and writes SHA256SUMS; these are build/packaging checks, not proof of interactive login. Old ARM64 adaptation sets Headless=OperatingSystem.IsLinux(), so it lacks a visible login on a headless NanoPi. Historical build run 42219027117 journal confirms successful build job; GitHub metadata also confirms historical ARM64 artifacts retained (e.g. 14702391329 from run44890803604, expiry 2027-02-19), contents not downloaded or executed. Current provider redirect silent_token is a distinct additional runtime issue; old component uses official VK Android application identity, authorization for CSQTT unconfirmed. Prior real VK hash validator success does not prove interactive token acquisition. Do not rollback security gate or reproduce third-party token collection; use supported registered OAuth application with verified Calls access. No code change, credential read, browser execution, install, or publication. Stockholm read-only, disk345MiB. Exact source comparison and limitation documented.

## 2026-12-04 — CHATGPT_CODEX_WEBKIT_PROGRESS_REVIEW
- Owner requested independent status review. At 17:05 UTC T6 /srv/build/csqtt-core/vk-webkit-20261204 contains 386 downloaded Debian archives, package-plan/download log, packages-sha256.json and extracted rootfs. Independent file size/hash verification 386/386 against local package manifest; authenticity beyond APT download records not independently established. Xvfb, x11vnc, websockify, noVNC HTML and libwebkit2gtk-4.1.so.0 present in rootfs, not installed via system dpkg. Download completed; archives197M/rootfs890M. Earlier Playwright preparation workspace vk-browser-accept-20261204 140M has dependency metadata/driver, not accepted executable. Existing source manifest differs only AGENTS.md (Codex start note); no extra source files. No running browser, new browser units, integration build or real authorization evidence observed. T6 controller ff7d68396affbc9153771fa17751fdb9b7b43209c56ec10604031505f135d2c1 PID664836; hydraroute26098, m-ui1041, tailscaled500136 unchanged/active/NRestarts0. RAM available2925MiB disk7.4GiB. Stockholm read-only, no recent project work, disk345MiB. No changes to live systems; no release. Codex local session not inspected, status of its remote client unknown. Remaining: isolated browser acceptance, supported provider authorization, panel integration and actual tests; do not treat preparation as completion.

## 2026-12-04 — CHATGPT_WEBKIT_ARM64_DISPLAY_ACCEPTANCE
- Owner requested continuation of Codex WebKit work. Used existing T6 extracted Debian rootfs /srv/build/csqtt-core/vk-webkit-20261204, no apt install. Verified GTK3.24/WebKit2.54 imports in isolated non-root systemd RootDirectory. Initial Xvfb failure traced to missing /bin/sh and writable XKB runtime directories; added lab-only usr/bin/sh -> bash (existing extracted executable), tmpfs XKB/X11 directories; corrected test initialization order (GTK import after DISPLAY). Rerender succeeded. Independent real ARM64 stack smoke: Xvfb, ephemeral GTK WebKit local synthetic HTML/JavaScript, x11vnc with disposable random password, websockify loopback, noVNC static HTTP200, valid WebSocket upgrade and RFB greeting, processes stopped. PrivateNetwork, PrivateTmp, PrivateDevices, NoNewPrivileges, UID65534, MemoryMax1000M, CPU7, runtime bound; no external connections or real credentials. Stack rc0; systemd peak233.4M and CPU3.357s. Shutdown emitted websockify child termination traceback and libgcrypt initialization warning; no residual process or listener observed. RFB authentication, framebuffer receipt/input, actual noVNC client, production session proxy, timeout/cancel and live VK login not tested. No browser or OAuth handler integrated into controller. Evidence T6 /srv/build/csqtt-core/vk-webkit-20261204/acceptance-20261204, SHA256SUMS fc04d52265e6b920439410c457ce0db06ca804591357f3c09cdfe3969267b748 (7/7 verified). T6 csqtt-core664836/hydraroute26098/m-ui1041/tailscaled500136 active unchanged NRestarts0; available2925MiB disk7.4GiB. No live panel, R3S or release changes. Continue only supported authorization with registered app and confirmed Calls access; do not copy third-party token acquisition.

## 2026-12-06 — CHATGPT_CODEX_WEBKIT_PANEL_REVIEW
- Owner requested review of Codex progress. T6 new source /srv/build/csqtt-core/src/core10-webkit-panel-20261206, workspace /srv/build/csqtt-core/webkit-panel-20261206. Compared to prior VKID module revision: six changed files plus five new source/docs files (AGENTS, policy patch, panel HTML, headless_main, token input tests changed; setup doc, staging script, noVNC client test, runtime Python, Go browser manager and tests added; use exact diff rather than counts). Go controller, lifecycle, UI and configurable registered-app OAuth implementation present. Actual static ARM64 controller 19221799 bytes SHA256 6c870bd97d1e86147deb62fc44cae7599e8d42bfb7279dd7e8a95cc23a82371b; exact source panel embedded once, three Core10 package pins present, headless/manager/test source matches staging. Source archive SHA379f8bda65477ea66c51fbc6304a04c561fee24fc7d3e2e24f93aca7070e72db. Test binaries exist. runtime-check.json reports ready, but full real-panel log FAIL: GSettings schemas missing, WebKit load error, showPage undefined, Cairo foreign surface converter absent, test nil-pointer at vk_browser_linux_test.go:269 (m.active cleared after UI close). Fix fixture/runtime and test before claiming acceptance; no complete regression or reproducibility report found. Full noVNC input/lifecycle and real provider authorization not accepted. No registered owner app/Calls permission yet. Read-only inspection only, no test execution or source changes. All live services equal Codex Dec6 baseline: csqtt-core664836 (old ff7d6839…), HR708932, M-UI719773, tailscaled500136 active NRestarts0. No browser workers or /run/csqtt-vk-* left. RAM2836MiB disk8.1GiB; build guard min2189MiB max40.692C. Local Codex session not accessible. Do not install candidate or publish before corrected independent acceptance and owner authorization.

## 2026-12-06 — OWNER_FREEZE_AUTO_API_KEEP_MANUAL_AUTO_VK
- Решение владельца: временно заморозить режим получения хешей Auto API (autoApi), оставить ручной (manual) и развивать Авто ВК (autoVk). Причина по сообщению владельца — прекращение поддержки анонимных звонков VK; независимо в этом этапе не проверялась. Код Auto API сохранять для возможного восстановления, но запретить новые запуски как в UI, так и через контроллер; не ломать необходимое завершение ранее запущенных операций. Предлагаемый UI: disabled option с пометкой «Временно недоступен», неактивные проверка Auto API и его специфичные воркеры. Старые настройки autoApi обрабатывать явно, без молчаливого запуска другого режима. Сохранить ручной импорт разрешённых ссылок/хешей и пользовательский вход через официальный веб-интерфейс VK. Авто ВК исследовать на предмет поддержки авторизованного браузерного сценария; не считать прежний auto_js подтверждённо рабочим, не перехватывать секреты/сессии и не обходить ограничения VK. Не смешивать режим получения хешей с отдельным режимом получения кредов vkAuthMode; проверить зависимости перед изменениями. Read-only T6: в исходниках core10-webkit-panel-20261206 Auto API пока активен, /vk/auto и связанные пути существуют; на 10:53 UTC идёт сборочный процесс Go и появились final/runtime в рабочей директории webkit-panel-20261206. Не редактировать одновременно с текущей работой Dot/Codex. Решение добавить в следующую кандидатную ревизию после согласования с исполнителем; рабочих панелей не менять, релиз не публиковать. В этом этапе изменения кода не внесены.

## 2026-12-06 — CHATGPT_DOT_WEBKIT_PROGRESS_AND_MODE_REVIEW
- Owner requested status check. T6 at 11:06 UTC: final/source-branch and final/candidate in /srv/build/csqtt-core/webkit-panel-20261206. Actual browser.log records responsive widths390/768/1280/1440/1920, REAL_NOVNC_7_TABS_LOADING_FRAMEBUFFER_MOUSE_KEYBOARD_TOUCH_PASS, screenshot, UI close and cancel PASS; controller.test still running, no final full lifecycle acceptance claimed. ttl.log PASS at 297.42s, regression.log all three listed packages ok, packaged ELF login/seven tabs/owner-only assets PASS unauth401/basic401/auth200, panel contract79 buttons/7 tabs/45 API paths. Earlier responsive failures retained. Candidate controller ~13MiB and rootfs archive325MiB present, final manifest not yet observed; no installation acceptance. Auto API freeze owner decision NOT implemented in inspected final/source-branch: autoApi option active, worker slider and check button active, /vk/auto still enters original code. Avoid parallel edits during active tests. Live CSQTT664836/HR708932/M-UI719773/Tailscale500136 all active NRestarts0; RAM2318MiB available during tests, disk6.7GiB. No real VK login proof. Inspection only, no source changes or production update.

## 2026-12-06 — CHATGPT_DOT_WEBKIT_FINAL_ACCEPTANCE_REVIEW
- Owner reported Dot finished. Independently inspected final/candidate on T6: all 14 listed SHA256SUMS entries match; manifest SHA b2a1f540c7349c8a850226b3ab741d493ad87699ac07e59f52ea059285bc5637. Controller static stripped ARM64 ELF 13500578 bytes SHA c3df8abbe0ffa1d29359f30d66ce22345a007df6034532fed40d370f3ed1f941; browser rootfs archive SHA 664dafc082eaa50e6ca4f6cd554368529bca301e65385425ab5189e18437fc59; local source commit 0a310a2f1a3f0c1ab4b36b1d9f13243abbdd74c5. Read REPORT.md and final logs. Real noVNC framebuffer/input/touch, widths390/768/1280/1440/1920, close/cancel/crash/timeout/repeat PASS, controller SIGKILL cleanup PASS, actual lifetime 297.42s PASS, synthetic token cases PASS, controller/VKID/Libs regression ok, packaged ELF login/asset authorization 401/401/200, static panel79 buttons/7 tabs/45 API PASS. GSettings/GIO cache, locale, Cairo, IIFE fixture, nil-pointer and canvas scaling fixes documented; initial IPv6 listener fixed per author report by Unix-only seccomp. Report peak225.6MiB; physical Android and real VK authorization/Calls not tested. Independent inspection verifies saved evidence and hashes, not a fresh full rerun. No remaining browser processes or runtime dirs. Live services CSQTT664836 old ff7d6839..., HR708932, M-UI719773, tailscaled500136 unchanged active NRestarts0; available2801MiB disk6.7GiB. Browser integration accepted as candidate based on evidence, NOT production or live VK acceptance. Owner's freeze Auto API decision still absent: UI option and check button enabled, backend /vk/auto unchanged; keep separate next revision, no concurrent edits, no installation/publication in this review.

## 2026-12-06 — CHATGPT_AUTOAPI_FREEZE_ARM64_CANDIDATE
- Owner requested completion following Dot browser acceptance. Separate revision /srv/build/csqtt-core/webkit-autoapi-frozen-20261206, based on local export 0a310a2f1a3f0c1ab4b36b1d9f13243abbdd74c5; accepted Dot files and live services preserved. UI disables autoApi option, check button, worker slider; explicit error on legacy autoApi save/connect/reconnect, no silent migration; backend blocks new /vk/auto and underlying AppCore/Bridge creation path, keeps existing cleanup implementation. Manual and existing autoVk remain selectable; credential mode unchanged. No new browser-based autoVk implementation or live VK authorization; existing autoVk still uses token-dependent bootstrap. No third-party OAuth identity, credential capture or restriction bypass introduced.
- Actual offline cached ARM64 controller build: /srv/build/csqtt-core/webkit-autoapi-frozen-20261206/candidate/csqtt-controller-linux-arm64 SHA256 ecdfd53b64de079cf86bf0e944bd21d1319ee5c95411758ef49c6cb2561b0d8d. Static ELF, exact embedded panel, Core10 pins verified. 27 targeted PASS entries including subtests; initial regression expected old autoApi settings accepted, now tests rejection and legacy-mode bootstrap independently while preserving manual/autoVk tests. Panel contract 79 buttons/7 tabs/45 paths PASS. API method analyzer separately fails on existing dynamic browser query paths in both Dot baseline and new revision; no false pass claimed. Actual isolated ELF smoke login/seven tabs/owner-only assets 401/401/200 and authenticated frozen /api/vk/auto and /api/settings HTTP409 PASS. Fresh controller and VKID package regression PASS (34.847s/0.004s); targeted Libs tests PASS; full native noVNC lifecycle not rerun. Original Dot browser archive unchanged; new candidate includes source patch, reports, prior acceptance and rollback procedure; 12/12 manifest verified, SHA256SUMS 43adc2d3b8dcb7c8426ce7515de89f5b8fffaacc7d8d383b6c5e0fc806d10b50. Dot baseline checksums reverified; no production installation/publication. T6 active unchanged CSQTT664836, HR708932, M-UI719773, tailscaled500136, zero restarts. R3S untouched. Remaining live VK use requires actual authorized supported provider flow; do not describe preserved Auto VK as verified working.

## 2026-12-06 — CHATGPT_VK_PUBLIC_WEBSITE_ARM64_CANDIDATE
- Owner requested ordinary web VK login in existing WebKit window. Separate revision /srv/build/csqtt-core/webkit-vk-website-20261206 based on accepted freeze candidate. Without configured OAuth, fixed public start URL https://calls.vk.com/; explicit test-only fixture flag, no production API/env control of it. Optional registered OAuth path retained; no callback interception in ordinary website mode, no capture/import of cookies/passwords/tokens, no credential changes. User operates official website, temporary profile and existing owner/session/noVNC restrictions retained. Existing Auto VK remains token-dependent; ordinary website is not automated call creation/authorization of CSQTT. Manual mode and freeze remain unchanged. No live login or call/tunnel tested. Use encrypted access channel.
- Actual isolated ephemeral WebKitGTK public page smoke on T6: main HTTP200 after HTTPS redirect to calls.vk.ru; no account or credential used. Earlier curl HEAD returned418, no avoidance measures. Separate new-revision synthetic native browser/noVNC tests PASS: framebuffer, mouse/keyboard/touch, widths390/768/1280/1440/1920, UI close, sequential cancel/crash/timeout/cancel, controller SIGKILL cleanup. URL selection, session authorization, freeze, synthetic OAuth tests PASS. Five-minute TTL from baseline not rerun. Panel contract79 buttons/7 tabs/45 API PASS. New static ARM64 ELF SHA256 12b3169c44d83fed003508970e323ebf355658675e3265fbf06dd508ce9dfd4a; exact embedded panel/runtime verified. Exact ELF isolated smoke login/seven tabs/assets401/401/200 and frozen requests409 PASS. Candidate /srv/build/csqtt-core/webkit-vk-website-20261206/candidate, 15/15 SHA256SUMS verified, manifest 73bcde4ea89def5e1c9879962a98237daf9e355052562826b957667d1d0c420d. Original freeze candidate checksums reverified; browser archive unchanged. All live services CSQTT664836/HR708932/M-UI719773/Tailscale500136 active unchanged zero restarts; no browser processes. No installation or release. Remaining actual owner login and manual/automatic client compatibility; do not claim complete Auto VK based on page load.

## 2026-12-06 — CHATGPT_ORIGINAL_VK_LOGIN_START_PAGE
- Owner approved replacing ordinary WebKit start page with https://m.vk.ru/login, matching original CSQTTR v2.5.3 (tag commit 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806, Constants.kt:150, VkAuthWebViewManager.kt:293). Separate revision /srv/build/csqtt-core/webkit-vk-login-20261206. Only fixed public start address, UI message/title, documentation and URL assertion changed; authorized optional OAuth and freeze policy remain. No new credential interception or third-party identity. Four targeted tests PASS, panel contract79 buttons/7 tabs/45 paths PASS; exact ELF smoke login/seven tabs/assets401/401/200 and freeze HTTP409 PASS; embedded HTML/runtime and URL verified. Controller SHA256 a96b13a7e65538fbb99cd089f5c088c01df1690f77be6804cf6c3bdfa8cfe4f9. Public WebKit smoke logged load-failed followed by main HTTPS HTTP200 m.vk.ru: subsequent finished event overwrote error in fixture result; exit zero is NOT evidence of usable login page. Actual login remains unverified, existing Auto VK token dependency unchanged. Native noVNC lifecycle not repeated for URL-only revision. Candidate 13/13 checksums verified, manifest 2c7f54943ae4edd12612608453b8960ccc730cfbe821012d1e3c97e2b3750534. Prior candidate unchanged. No installation or release; all four live services unchanged active with zero restarts; no browser processes. No actual user account or credentials used.

## 2026-12-06 — CHATGPT_VK_TWO_PHASE_AUTHORIZED_CANDIDATE
- Owner requested original two-stage login behavior. Separate revision /srv/build/csqtt-core/webkit-vk-two-phase-20261206. Stage LOGIN always opens original https://m.vk.ru/login. With registered OAuth client and confirmed Calls permission, user-operated native GTK Continue Authorization button initiates existing PKCE flow in same ephemeral browser; phase TOKEN reflected in UI. Explicit user continuation is a deliberate difference from original automatic detection. Callback before continuation rejected; no cookie/password scraping, no borrowed application identity, no new token extraction or bypass. Existing atomic save/permission checks retained, modal closes and panel refreshes on success. Missing app/approval blocks stage 2, not ordinary website navigation. Manual mode and Auto API freeze unchanged. No real VK account, app registration, Calls access or end-to-end tunnel verified; previous m.vk.ru smoke had load failure despite HTTP200. New native second-phase button tested through source/spec and synthetic transition, not actual VK.
- Controller SHA256 5b293519384c0400eac1dd98827651fc7f7f7ae473add80b24f0c77af58e1e42; 12 targeted PASS entries incl subtests, VKID package PASS, panel contract79/7/45 PASS. Real native noVNC synthetic fixture framebuffer/mouse/keyboard/touch/responsive widths390/768/1280/1440/1920, repeated launch/cancel/crash/timeout and SIGKILL cleanup PASS; full five-minute TTL not repeated. Exact embedded UI/runtime, isolated real ELF smoke login/seven tabs/assets401/401/200 and frozen requests409 PASS. Candidate 13/13 checksums verified, manifest 5151d0d136100fcf84e3dfd107506490c69976cf7aac0bb599abb0a0332267c0; previous candidate verified unchanged. Live services CSQTT664836/HR708932/M-UI719773/Tailscale500136 active zero restarts; disk6.4GiB. No installation/publication. Journals record actual limitations; existing Auto VK still requires authorized token. Use encrypted panel access for real login.

## 2026-12-06 — CHATGPT_AUTO_VK_BROWSER_VS_NATIVE_REVIEW
- Owner requested verification of Auto VK call creation and ordinary browser behavior. Read-only inspection of current two-phase candidate and original CSQTTR v2.5.3 source at 84a2ce84dd4ac0716ceabd1b9a9ae455e6e86806. Staged bridge selects auto_js modes, passes saved authorized token to pinned Rust client; original rust-client/main.rs:314-320 calls vk_js_calls::start; vk_js_calls.rs uses native HTTP client, independent of WebView. Ordinary WebKit session is ephemeral and not the call creator. Existing design is not equivalent to a user-operated browser call. No live token, account, calls, tunnel or new provider requests tested; no restriction bypass, no secrets accessed, no changes to source or production. Candidate manifest reverified; T6 live services active unchanged. A supported user-created call in official website and manual use of its share link is a distinct workflow; current client compatibility with authenticated calls is unverified. Automatic browser call/tunnel integration not established.

## 2026-12-06 — CHATGPT_RUST_CLIENT_PATH_RECONFIRMED
- Owner chose original Rust client call path rather than browser call automation. Existing two-phase candidate already implements that architecture; no redundant code changes. Read-only inspection verified installed ARM64 client /usr/local/libexec/csqtt-core/bin/csqtt-client-250 SHA256 4880177f7e8f37675294f6f592a957d4cd89da72f6ec1c1371f54eaad0fac458 exactly matches controller pin. Candidate controller remains 5b293519384c0400eac1dd98827651fc7f7f7ae473add80b24f0c77af58e1e42; manifest reverified. Fresh isolated offline targeted test run saved /srv/build/csqtt-core/webkit-vk-two-phase-20261206/rust-client-review.log: 24 PASS entries including subtests, covering Auto VK mode-scoped synthetic handoff, client integrity refusal, authorized two-phase config, synthetic token promotion/failure, preserved previous token and frozen Auto API HTTP/core. No real account/token read or provider call, no actual Rust call creation/tunnel acceptance. Existing authorized application prerequisite remains; no alternative credential acquisition, provider restriction bypass, or third-party identity. No installation or release; all four live services unchanged active NRestarts0.

## 2026-12-06 — CHATGPT_REMAINING_VK_DEFECTS_REVIEW
- Reverified two-phase candidate 13/13 checksums and pinned original ARM64 client hash. New separate diagnostics under /srv/build/csqtt-core/webkit-vk-two-phase-20261206/review-remaining. Strict public page test exposes old false-positive bug: WebKitNetworkError 302 (cancelled), HTTP200, exit2. Navigation-aware test observes first load cancelled after commit, second load committed/finished and stable for 4s, HTTP200 m.vk.ru title present, exit0. No user login, credentials, cookies, or provider token access. Actual browser runtime currently emits load_error for every load-failed and does not restore normal message after successful navigation; false error message is a confirmed code defect. No production/source changes; diagnostics only. Isolated browser environment additionally reported missing D-Bus machine-id and GStreamer fakevideosink/WebVTT warnings; multimedia compatibility not tested, do not equate warnings with OAuth failure.
- Fresh isolated offline OAuth/controller/Libs tests: 38 PASS entries including subtests, log review-remaining/offline-review.log. Covered synthetic OAuth exchange, invalid config, owner/state/replay/expiry/cancellation, refused responses, redaction, permissions and token promotion, verified-client launch refusal, mode-scoped synthetic handoff and atomic import. Presence-only inspection of /etc/csqtt-core/panel.env shows client ID, registered callback, scope, Calls approval and browser rootfs override not configured. Real OAuth token issuance/compatibility, live call creation and tunnel remain unverified. No credentials printed, no new real call attempted. Live CSQTT/HR/M-UI/Tailscale active with unchanged PIDs and zero restarts. No install or release.

## 2026-12-06 — CHATGPT_VK_NAVIGATION_STATUS_FIX
- Owner requested correction of confirmed defects. Separate ARM64 candidate /srv/build/csqtt-core/webkit-vk-navigation-fix-20261206. WebKit load-failed now distinguishes WebKitNetworkError CANCELLED from genuine error; FINISHED following failure does not mark success. New navigation clears stale error, successful navigation restores current phase message. HTTP error status remains failure. Display readiness and page loading separated in controller state; frontend spinner reflects pageLoading, noVNC connect no longer overwrites current message. Added TestVKBrowserNavigationStatus for pre-ready error, recovery in both login/token phases, terminal state preservation. Registered-client PKCE, permission checks, token preservation, Auto API freeze and pinned original Rust client unchanged.
- 13 targeted PASS entries including subtests, VKID package PASS, panel contract79/7/45 PASS. Real native noVNC fixture PASS at widths390/768/1280/1440/1920 with framebuffer, mouse, keyboard, touch, close/cancel/crash/timeout and controller SIGKILL cleanup. Exact ELF embedded UI/runtime and isolated login/seven tabs/assets401/401/200/frozen requests409 PASS. Controller SHA256 558f2b21be025a366c8937b9a3741168b793cd28959738b7f8eaf3e53590013e. Candidate 13/13 checksums verified; manifest e207e152cf0333fa9e273e228b0097db28e6d69660bdeb9c19380e8f12a1d46d. Previous candidate verified intact. Earlier public navigation diagnostic confirmed HTTP200 after cancellation and second load; corrected embedded runtime not yet exercised against actual VK account. No real token, call, or tunnel tested; five-minute TTL not repeated. D-Bus machine-id/GStreamer warnings not demonstrated blockers, unchanged rootfs, multimedia permissions remain disabled for authorization. No installation or release; live CSQTT/HR/M-UI/Tailscale active with unchanged PIDs and zero restarts. Free disk6.3GiB.

## 2026-12-06 — CHATGPT_OFFLINE_AUTHORIZATION_AND_BRIDGE_SIMULATION
- Owner requested synthetic end-to-end simulation. Separate test-only workspace /srv/build/csqtt-core/vk-offline-integration-test-20261206; copied staged source from navigation-fix candidate, no production/source overlay modification. New offline_integration_test.go exercises real browser manager with synthetic worker/exchange, real AppCore temporary HOME/DB/token storage0600, abstract call refusal fixture, real Bridge.StartTunnel/StopTunnel UDP connection and fake TUN/loopback echo peer. Refused/expired/missing permission preserve previous token; synthetic success replaces token; refusal does not start local transport. Two cycles, 2048 datagrams of1024 bytes each, total4194304 verified roundtrip payload bytes, zero mismatches; peer close detected by test read error, explicit cleanup and reconnect, old UDP fd closed. No automatic reconnect implementation validated; no actual Rust process, VK Calls protocol, TURN or live provider account/token used. Existing native noVNC fixture acceptance from same candidate retained, not a single real browser-to-call run.
- Fresh isolated offline run 32 PASS entries incl subtests across controller/OAuth/Libs; includes actual production storage, mode-scoped synthetic handoff, replay/expiry/refusal, startup reservation and bridge rollback. Test environment PrivateNetwork/PrivateTmp/PrivateDevices, ProtectSystem strict, ProtectHome, NoNewPrivileges, resource caps. Log integration.log and standalone test source retained. Candidate 13/13 checksums reverified; no build/install/release, no change to previous binaries. Live T6 CSQTT664836/HR708932/M-UI719773/Tailscale500136 active zero restarts. Remaining real authorized token issuance, provider acceptance, Rust call and TURN data path unverified; simulation does not establish them.

## 2026-12-06 — CHATGPT_NATIVE_RUST_AND_DEPLOY_STATUS_REVIEW
- Prior native Rust offline test review: /srv/build/csqtt-core/rust-native-offline-review-20261206. Actual pinned release ELF startup/password environment guard and invalid configuration PASS. Historical ref253 Rust test artifact bcede3dacb3b72b265f1b50e58cf30ceae214ed4d6c64799850f48c72212a1ef verified against manifest, copied read-only archive to executable test-only file; original unchanged. 14 selected tests PASS plus 3 local TURN integration tests PASS and 1 ignored (getconf timeout test needs separate CSQTT server/peer). 18 passed total including release ELF check. No real VK token/call/tunnel; native test build is not release executable.
- Owner asked Deploy Manager status before installing server. Current navigation-fix candidate 13/13 checksums verified. Integrated manager uses Core10 server package pins: ARM64 3e95b5c31aa5f27876407c67615b3864256d073a8c6bfe9cec9e5133f46d6424, AMD64 bcd8c5e052e5bae4f09f1c67fe37cd1c6c5cbe5ec973d4e6e5352cc605c6b8fc, ARMv7 539a33ebe2099eff6a5ce088968e5583838127995a3b85a6d710106331fc397d; all actual files match. Installer SHA383d1b4a7d11696f11231ed92f421258403df22ad252407786667a1a9c347e71. Fresh isolated manager tests 642 PASS entries including subtests, 9 SKIP, no failed (36.508s), deploy-manager-review.log. Skips require authenticated stdio SFTP fixture, pinned package/installer fixtures, actual ARM64 inventory or explicit remote endpoint. Production approved=false; labAdmissionReviewed=false; historical lab pin set still Core9, does not admit Core10. Existing csqtt25 coexistence refusal intentionally retained pending real lifecycle acceptance. Amsterdam read-only check csqtt PID48347 ports45000/45002/45004 and csqtt25 PID53166 ports46000/46002/46004 active NRestarts0; csqtt-core inactive, 47000/47002 absent from listeners. T6 services unchanged. No installation, no admission changes, no release. Next step isolated server lifecycle acceptance with correct Core10 assets and independently reviewed lab configuration before approval; do not install on live Amsterdam alongside existing instances until evidence and authorization.
