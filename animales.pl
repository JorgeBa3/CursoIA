% Comentario

% Hechos

masgrande(cuervo, luciernaga).
masgrande(leon, cuervo).
masgrande(ballena, leon).



% Regla

muchomasgrande(X, Z) :-
    masgrande(X, Y) ,
    masgrande(Y, Z).



