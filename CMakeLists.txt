cmake_minimum_required(VERSION 3.16)
project(SlopeLimiterDemo C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTORCC ON)

find_package(Qt5 REQUIRED COMPONENTS Widgets)

# Le paquet VTK d'Ubuntu est compile avec le support MPI active.
# VTK-targets.cmake reference VTK::mpi -> MPI::MPI_C meme si "mpi"
# n'est pas demande dans COMPONENTS ci-dessous, donc MPI doit etre
# resolu avant find_package(VTK), meme si ce projet ne l'utilise pas.
find_package(MPI QUIET)

find_package(VTK REQUIRED COMPONENTS 
    CommonCore
    CommonDataModel
    FiltersSources
    FiltersCore
    InteractionStyle
    RenderingCore
    RenderingOpenGL2
    GUISupportQt
    RenderingAnnotation
)

add_executable(SlopeLimiterDemo main.cpp)

target_link_libraries(SlopeLimiterDemo PRIVATE 
    Qt5::Widgets
    ${VTK_LIBRARIES}
)

vtk_module_autoinit(
    TARGETS SlopeLimiterDemo
    MODULES ${VTK_LIBRARIES}
)