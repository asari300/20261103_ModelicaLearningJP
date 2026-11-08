%% C の NIF（src/C/thermal-fmu-nif）を読み、C 製の熱 FMU を動かす（S024）。Gleam と Elixir の両方から使う。
%% THERMAL_FMU_NIF に NIF の .so のパス（拡張子なし）、THERMAL_FMU_SO に FMU の共有ライブラリのパスを入れて呼ぶ。
-module(thermal_fmu_nif).
-export([run/1, so_path/0]).
-nifs([run/1]).
-on_load(init/0).

init() ->
    case os:getenv("THERMAL_FMU_NIF") of
        false -> {error, thermal_fmu_nif_unset};
        Path -> erlang:load_nif(Path, 0)
    end.

run(_SoPath) -> erlang:nif_error(nif_not_loaded).

so_path() ->
    case os:getenv("THERMAL_FMU_SO") of
        false -> erlang:error(thermal_fmu_so_unset);
        Path -> unicode:characters_to_binary(Path)
    end.
