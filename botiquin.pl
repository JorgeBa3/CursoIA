% ---------- HECHOS ----------
% medicamento(Nombre, Precio, Stock).
medicamento(paracetamol, 15, 40).
medicamento(ibuprofeno,  20, 25).
medicamento(aspirina,    12,  3).
medicamento(amoxicilina, 45, 10).
medicamento(loratadina,  18,  0).
medicamento(omeprazol,   25, 15).
medicamento(diazepam,    60,  4).
medicamento(warfarina,   80,  6).
medicamento(metformina,  35, 20).
medicamento(salbutamol,  55,  2).
medicamento(agua_fria,   10, 20).


% tratamiento(Medicamento, Sintoma).
tratamiento(paracetamol, dolor).
tratamiento(ibuprofeno,  dolor).
tratamiento(aspirina,    dolor).
tratamiento(paracetamol, fiebre).
tratamiento(agua_fria, fiebre).
tratamiento(amoxicilina, infeccion).
tratamiento(loratadina,  alergia).
tratamiento(omeprazol,   acidez).

% interaccion(A, B).  Cada pareja 
% se escribe una sola vez.
interaccion(warfarina, aspirina).
interaccion(warfarina, ibuprofeno).
interaccion(aspirina,  ibuprofeno).
interaccion(diazepam,   alcohol).

% ---------- REGLAS ----------
% 1. La interacción vale en los dos sentidos.
interactuan(A, B) :- interaccion(A, B).
interactuan(A, B) :- interaccion(B, A).

% 2. Hay existencias.
disponible(M) :- 
    medicamento(M, _, Stock), 
    Stock > 0.

% 3. Negación: M no choca con nada de lo que ya toma.
puede_tomar(M, Actuales) :-
    \+ ( member(X, Actuales), interactuan(M, X) ).

% 4. Recursividad: costo de una lista de medicamentos.
costo([], 0).
costo([M|Resto], Total) :-
    medicamento(M, Precio, _),
    costo(Resto, Subtotal),
    Total is Precio + Subtotal.

% 5. Corte: el PRIMER medicamento que
% trata el síntoma,
% está disponible y no choca con lo que 
% ya toma.
recomendar(Sintoma, Actuales, M) :-
    tratamiento(M, Sintoma),
    disponible(M),
    puede_tomar(M, Actuales),
    !.

% ---------- CONSULTAS DE PRUEBA ----------
% ?- interactuan(aspirina, warfarina).        true.
% ?- tratamiento(M, dolor).                   M = paracetamol ; ibuprofeno ; aspirina.
% ?- disponible(loratadina).                  false.
% ?- puede_tomar(ibuprofeno, [warfarina]).    false.
% ?- costo([paracetamol, omeprazol], T).      T = 40.
% ?- recomendar(dolor, [warfarina], M).       M = paracetamol.
% ?- recomendar(alergia, [], M).              false.
