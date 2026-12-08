% Hechos sobre enfermedades
sintoma(gripe, fiebre).
sintoma(gripe, tos).
sintoma(resfriado, estornudos).
sintoma(resfriado, congestión).
sintoma(covid, fiebre).
sintoma(covid, tos).
sintoma(covid, dolor_cabeza).
sintoma(artritis, dolor_articulaciones).
sintoma(diabetes, sed_excesiva).


% Sintomas que tiene el paciente
paciente(fiebre).
paciente(dolor_articulaciones).
paciente(dolor_cabeza).

% listar todas las enfermedades que tienen un sintoma que tiene el paciente
enfermedad(E) :-
    sintoma(E, S),
    paciente(S).

% Calcular porcentaje
porcentaje_enfermedad(E, P) :-
    findall(S, sintoma(E, S), SintomasEnfermedad),
    findall(S, paciente(S), SintomasPaciente),
    intersection(SintomasEnfermedad, SintomasPaciente, SintomasComunes),
    length(SintomasComunes, Comunes),
    length(SintomasEnfermedad, Total),
    Total > 0,
    P is (Comunes / Total) * 100.

% ejemplo llamada: porcentaje_enfermedad(covid, P).