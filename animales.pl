% Hechos
masgrande(ballena, elefante).
masgrande(elefante, leon).
masgrande(leon, oveja).

% Reglas 
% Caso base
muchomasgrande(A, B) :-
    masgrande(A, B).

% Caso recursivo
muchomasgrande(A, C) :-
    masgrande(A, B),
    muchomasgrande(B, C).
    